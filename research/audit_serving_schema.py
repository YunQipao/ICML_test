#!/usr/bin/env python3
"""Audit released identifiers and schemas before choosing a replay experiment."""
import csv
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import tarfile


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "serving"


def archive_rows(path):
    with tarfile.open(path, "r|gz") as archive:
        for member in archive:
            if not member.isfile() or not member.name.endswith(".jsonl.gz"):
                continue
            compressed = archive.extractfile(member)
            if compressed is None:
                raise ValueError(f"Cannot read {member.name}")
            with gzip.GzipFile(fileobj=io.BytesIO(compressed.read())) as stream:
                for line in stream:
                    yield json.loads(line)


def confirmed(path, expected):
    checksum = sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            checksum.update(block)
    if checksum.hexdigest() != expected:
        raise ValueError(f"Digest mismatch: {path.name}")


def check_copilot(path):
    counts = dict(sessions=0, turns=0, llm_calls=0, tool_batches=0,
                  matching_parent_ids=0, unlinked_parent_ids=0,
                  tool_batches_with_explicit_queue_id=0)
    for session in archive_rows(path):
        counts["sessions"] += 1
        for turn in session["turns"]:
            counts["turns"] += 1
            calls = turn["llm_calls"]
            batches = turn["tool_batches"]
            counts["llm_calls"] += len(calls)
            counts["tool_batches"] += len(batches)
            ids = {row["message_id"] for row in calls if row.get("message_id")}
            for group in batches:
                joined = group.get("request_id") in ids
                counts["matching_parent_ids" if joined else "unlinked_parent_ids"] += 1
                counts["tool_batches_with_explicit_queue_id"] += "queue_id" in group
    return counts


def main():
    index = json.loads((ROOT / "research" / "serving_input_provenance.json").read_text())
    result = {}
    for name, item in index.items():
        path = DATA / name
        confirmed(path, item["sha256"])
        if name.endswith(".csv"):
            with path.open() as stream:
                reader = csv.DictReader(stream)
                result[name] = {"columns": reader.fieldnames, "requests": sum(1 for _ in reader)}
        else:
            result[name] = check_copilot(path)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
