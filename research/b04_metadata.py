#!/usr/bin/env python3
"""Check the fixed B04 sample and strict temporal-prefix coverage without emitting text."""
from collections import Counter
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
STRATA = {"knowledge-update": 72, "temporal-reasoning": 127}
SAMPLE_SALT = "B04-lme-oracle-sample-v1|"
PACKET_SALT = "B04-lme-oracle-packet-v1|"


def time_key(value):
    return datetime.strptime(value, "%Y/%m/%d (%a) %H:%M")


def order(salt, item):
    key = item["question_id"]
    return sha256((salt + key).encode("utf-8")).hexdigest(), key


def main():
    source = ROOT / "data/longmemeval/longmemeval_oracle.json"
    index = json.loads((ROOT / "research/longmemeval_input_provenance.json").read_bytes())
    source_bytes = source.read_bytes()
    if sha256(source_bytes).hexdigest() != index["sha256"]:
        raise ValueError("Pinned LongMemEval artifact changed")
    data = json.loads(source_bytes)
    if len(data) != 500 or len({item["question_id"] for item in data}) != 500:
        raise ValueError("Expected 500 distinct questions")
    selected = []
    counts = {}
    for name, expected_count in STRATA.items():
        eligible = [item for item in data if item["question_type"] == name
                    and not item["question_id"].endswith("_abs")]
        if len(eligible) != expected_count:
            raise ValueError(f"Unexpected stratum size {name}")
        draws = sorted(eligible, key=lambda row: order(SAMPLE_SALT, row))[:30]
        stats = Counter()
        for item in draws:
            question_time = time_key(item["question_date"])
            session_times = [time_key(value) for value in item["haystack_dates"]]
            if len(set(session_times)) != len(session_times) or not (
                len(session_times) == len(item["haystack_sessions"]) == len(item["haystack_session_ids"])
            ):
                raise ValueError("Invalid session alignment or timestamp duplication")
            late = sum(t > question_time for t in session_times)
            tied = sum(t == question_time for t in session_times)
            stats.update(ordered=1, sessions=len(session_times), later_sessions=late,
                         same_time_sessions=tied, tasks_with_later_sessions=bool(late),
                         tasks_with_same_time_sessions=bool(tied),
                         tasks_with_empty_strict_prefix=not any(t < question_time for t in session_times))
        counts[name] = {"frame_tasks": len(eligible), **stats}
        selected.extend(draws)
    packet = sorted(selected, key=lambda row: order(PACKET_SALT, row))
    ordered_ids = json.dumps([row["question_id"] for row in packet], separators=(",", ":"))
    print(json.dumps({
        "study": "B04 timestamp feasibility audit",
        "dataset_sha256": index["sha256"],
        "selected_questions": len(packet),
        "ordered_id_list_sha256": sha256(ordered_ids.encode("utf-8")).hexdigest(),
        "stats": counts,
        "evidence_type": "dataset metadata",
    }, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
