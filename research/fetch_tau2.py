#!/usr/bin/env python3
"""Recover the pinned public scoring artifacts and verify their content hashes."""
from hashlib import sha256
import json
from pathlib import Path
import urllib.request


def hash_file(path):
    checksum = sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            checksum.update(block)
    return checksum.hexdigest()


def main():
    project = Path(__file__).resolve().parents[1]
    index = json.loads((project / "research" / "input_provenance.json").read_text())
    destination = project / "data" / "tau2"
    destination.mkdir(parents=True, exist_ok=True)
    for name, record in index["files"].items():
        target = destination / name
        if target.exists():
            if hash_file(target) != record["sha256"]:
                raise ValueError(f"Existing artifact differs from the pinned hash: {target}")
            print(f"VERIFIED {name}")
            continue
        partial = target.with_suffix(".download")
        with urllib.request.urlopen(record["url"], timeout=45) as source, partial.open("xb") as out:
            total = 0
            for block in iter(lambda: source.read(1 << 20), b""):
                total += len(block)
                if total > record["bytes"]:
                    raise ValueError(f"Downloaded artifact exceeds pinned size: {partial}")
                out.write(block)
        if hash_file(partial) != record["sha256"]:
            raise ValueError(f"Downloaded artifact differs from the pinned hash: {partial}")
        partial.rename(target)
        print(f"DOWNLOADED {name}")


if __name__ == "__main__":
    main()
