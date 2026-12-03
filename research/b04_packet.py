#!/usr/bin/env python3
"""Build the fixed, answer-blind B04 pilot packet in a fresh output directory."""
import hashlib
import json
from pathlib import Path
import sys

from b04_metadata import PACKET_SALT, ROOT, SAMPLE_SALT, STRATA, order, time_key


def main(destination):
    data = (ROOT / "data/longmemeval/longmemeval_oracle.json").read_bytes()
    source_record = json.loads((ROOT / "research/longmemeval_input_provenance.json").read_text())
    if hashlib.sha256(data).hexdigest() != source_record["sha256"]:
        raise ValueError("Pinned data hash mismatch")
    rows = json.loads(data)
    selected = []
    for stratum, expected in STRATA.items():
        pool = [row for row in rows if row["question_type"] == stratum
                and not row["question_id"].endswith("_abs")]
        if len(pool) != expected:
            raise ValueError("Unexpected stratum size")
        selected.extend(sorted(pool, key=lambda row: order(SAMPLE_SALT, row))[:4])
    destination.mkdir()
    manifest = {}
    for number, row in enumerate(sorted(selected, key=lambda item: order(PACKET_SALT, item)), 1):
        question_time = time_key(row["question_date"])
        sessions = []
        source_pairs = zip(row["haystack_dates"], row["haystack_sessions"])
        for stamp, messages in sorted(source_pairs, key=lambda pair: time_key(pair[0])):
            if time_key(stamp) < question_time:
                turns = [{"role": message["role"], "text": message["content"]} for message in messages]
                sessions.append({"at": stamp, "turns": turns})
        case = f"Q{number:02d}"
        packet = {"case": case, "question_at": row["question_date"], "question": row["question"],
                  "prior_sessions": sessions}
        blob = json.dumps(packet, indent=2, ensure_ascii=False).encode("utf-8")
        (destination / f"{case}.json").write_bytes(blob)
        manifest[f"{case}.json"] = hashlib.sha256(blob).hexdigest()
    (destination / "SHA256SUMS").write_text(
        "".join(f"{value}  {name}\n" for name, value in manifest.items())
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
