#!/usr/bin/env python3
"""Create a content-addressed manifest and record an existing independent approval."""
import argparse
import json
from pathlib import Path

from run import digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("--designer", required=True)
    parser.add_argument("--engineer", required=True)
    parser.add_argument("--reviewer", required=True)
    parser.add_argument("--review", required=True)
    parser.add_argument("--device", choices=("cpu", "gpu"), default="cpu")
    parser.add_argument("--wall-seconds", type=int, required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--file", action="append", required=True)
    parser.add_argument("--output", action="append", required=True)
    parser.add_argument("--execute", nargs=argparse.REMAINDER, required=True)
    options = parser.parse_args()
    project = Path(__file__).resolve().parents[1]
    tasks = project / "tasks"
    if Path(options.name).name != options.name:
        parser.error("Task name must be a single path component")
    if options.reviewer in (options.designer, options.engineer):
        parser.error("Approval requires an independent reviewer")
    if not options.execute:
        parser.error("Provide an argument vector after --execute")
    tasks.mkdir(exist_ok=True)
    manifest = tasks / f"{options.name}.json"
    approval = tasks / f"{options.name}.approval.json"
    if manifest.exists() or approval.exists():
        parser.error("Create a new name for a changed manifest or approval")
    review = project / options.review
    inputs = {name: digest(project / name) for name in options.file}
    inputs[options.review] = digest(review)
    task = {
        "experiment": options.name,
        "device": options.device,
        "wall_seconds": options.wall_seconds,
        "seed": options.seed,
        "designer": options.designer,
        "engineer": options.engineer,
        "command": options.execute,
        "inputs": inputs,
        "required_outputs": options.output,
    }
    with manifest.open("x") as file:
        file.write(json.dumps(task, ensure_ascii=False, indent=2) + "\n")
    with approval.open("x") as file:
        file.write(json.dumps({
            "decision": "GO",
            "reviewer": options.reviewer,
            "review": options.review,
            "review_sha256": digest(review),
            "manifest_sha256": digest(manifest),
        }, ensure_ascii=False, indent=2) + "\n")
    print(digest(manifest), manifest.relative_to(project))


if __name__ == "__main__":
    main()
