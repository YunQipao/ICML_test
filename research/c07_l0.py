#!/usr/bin/env python3
"""Count evidence availability, not latent synchronous joins, in C07's fixed week."""
from collections import Counter, defaultdict
from datetime import date, timedelta
from hashlib import sha256
import io
import json
import os
from pathlib import Path

import zstandard

ROOT = Path(__file__).resolve().parents[1]
RELEASE = "2ae3d352d6f7ce83fcdd8d01f1446867ec07a94d"
FIRST = date(2026, 8, 30)
DATES = [str(FIRST + timedelta(days=offset)) for offset in range(7)]


def checksum(path):
    with path.open("rb") as file:
        digest = sha256()
        for block in iter(lambda: file.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def walk(session, fields, counters):
    pending = [session]
    has_nested_siblings = False
    child_group_count = 0
    while pending:
        current = pending.pop()
        fields["session"].update(current.keys())
        for request in current.get("requests") or ():
            counters["requests"] += 1
            fields["request"].update(request.keys())
            siblings = set()
            for call in request.get("tool_calls") or ():
                counters["tool_calls"] += 1
                fields["tool_call"].update(call.keys())
                child = call.get("subagent")
                if isinstance(child, dict):
                    counters["embedded_child_sessions"] += 1
                    pending.append(child)
                    child_id = child.get("session_id")
                    if isinstance(child_id, str) and child_id:
                        siblings.add(child_id)
                    else:
                        counters["embedded_child_sessions_missing_id"] += 1
            if len(siblings) >= 2:
                has_nested_siblings = True
                child_group_count += 1
    return has_nested_siblings, child_group_count


def audit(root, index):
    equivalent = index.get("equivalent_pinned_release", {})
    if equivalent.get("revision") != RELEASE or equivalent.get("equal_sha256_for_all") != 7:
        raise ValueError("Seven inputs must match the preregistered release")
    fields = defaultdict(Counter)
    groups = defaultdict(Counter)
    counts = Counter()
    users = Counter()
    identities = set()
    records = index["files"]
    expected_names = {f"{day}.jsonl.zst" for day in DATES}
    if set(records) != expected_names:
        raise ValueError("Unexpected date or missing release shard")
    for day in DATES:
        name = f"{day}.jsonl.zst"
        path = root / name
        if checksum(path) != records[name]["sha256"]:
            raise ValueError(f"Hash mismatch: {name}")
        with path.open("rb") as compressed, zstandard.ZstdDecompressor().stream_reader(compressed) as reader:
            with io.TextIOWrapper(io.BufferedReader(reader), encoding="utf-8") as stream:
                for line in stream:
                    session = json.loads(line)
                    counts["parsed_rows"] += 1
                    identity = session.get("session_id")
                    if not isinstance(identity, str) or not identity:
                        counts["missing_top_level_session_id"] += 1
                        continue
                    if identity in identities:
                        counts["duplicate_top_level_session_id"] += 1
                        continue
                    identities.add(identity)
                    if session.get("day") != day:
                        counts["disagrees_with_shard_day"] += 1
                    harness = session.get("harness") or "(unrecorded)"
                    day_group = groups[day, harness]
                    day_group["parsed_unique_sessions"] += 1
                    user = session.get("user_id")
                    if user:
                        users[user] += 1
                    else:
                        counts["missing_user_cluster"] += 1
                    nest, eligible_batches = walk(session, fields, counts)
                    day_group["nested_sibling_candidates"] += int(nest)
                    counts["nested_sibling_candidates"] += int(nest)
                    counts["parent_requests_with_nested_siblings"] += eligible_batches
    return {
        "release_revision": RELEASE,
        "shards_verified_and_parsed": len(DATES),
        "counts": dict(counts),
        "unique_top_level_sessions": len(identities),
        "strict_join_evidence_count": 0,
        "strict_join_reason": "No version-matched mapping for terminal completion IDs and wait-all membership",
        "real_join_count_bound_within_released_sessions": [0, len(identities)],
        "distinct_user_clusters": len(users),
        "largest_user_cluster_share": max(users.values(), default=0) / max(len(identities), 1),
        "observed_field_counts": {kind: dict(count) for kind, count in fields.items()},
        "by_day_and_harness": [
            {"date": day, "harness": harness, **group}
            for (day, harness), group in sorted(groups.items())
        ],
    }


def main():
    provenance = json.loads((ROOT / "research/harvard_input_provenance.json").read_text())
    output = Path(os.environ["ICML_RUN_DIR"]) / "c07-l0.json"
    result = audit(ROOT / "data/harvard", provenance)
    with output.open("x") as stream:
        json.dump(result, stream, indent=2)
    print(f"C07 parsed {result['unique_top_level_sessions']} top-level sessions.")


if __name__ == "__main__":
    main()
