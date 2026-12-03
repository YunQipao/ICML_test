#!/usr/bin/env python3
"""Check a preregistered, index-preserving join-order revision of A06 L0."""
from dataclasses import replace
import json
import os
from pathlib import Path
import sqlite3

import a06_l0 as base


def anchored(task):
    table = "qualifying_result" if task.name == "F06" else "race_result"
    full = task.full.replace(
        f"FROM {table} JOIN race ON race_id = race.id",
        f"FROM race CROSS JOIN {table} ON {table}.race_id = race.id",
    )
    rows = task.rows.replace(
        "FROM race_data JOIN race ON race_id = race.id",
        "FROM race CROSS JOIN race_data ON race_data.race_id = race.id",
    )
    if full == task.full or rows == task.rows:
        raise ValueError("An expected join was not rewritten")
    return replace(task, full=full, rows=rows)


def measure_versions(task, alternative, path, groups, granularity):
    default = base.cases(task, path, groups, granularity)
    year_first = base.cases(alternative, path, groups, granularity)
    full = min(default["full"]["median_steps"], year_first["full"]["median_steps"])
    parts = [probe["median_steps"] for probe in year_first["probes"]]
    return default, year_first, full, parts


def revised_case(task, path):
    alternative = anchored(task)
    keys = list(range(task.start, task.end + 1))
    groups = [keys[index:index + 4] for index in range(0, len(keys), 4)]
    null_empty = task.mode == "nonnull_ratio"
    default_result = base.aligned(keys, base.query(path, task.full)[0], null_empty)
    anchored_result = base.aligned(keys, base.query(path, alternative.full)[0], null_empty)
    if any(not base.equal(anchored_result[key], default_result[key]) for key in keys):
        raise ValueError("Full-query alternatives are not semantically equivalent")
    wrong = base.aligned(keys, base.query(path, task.mutant)[0], null_empty)
    for variant in (task, alternative):
        for group in groups:
            statement, params = base.local_statement(variant, group)
            raw, _ = base.query(path, statement, params)
            values = base.reduce_rows(task, group, raw)
            if any(not base.equal(values[key], default_result[key]) for key in group):
                raise ValueError("A local result differs from the original full reference")

    limit = base.F_LIMIT
    coarse = measure_versions(task, alternative, path, groups, 100)
    fine = None
    _, _, full, partials = coarse
    cutoff = .45 * min(limit, full)

    def near(value, boundary):
        return abs(value - boundary) <= .05 * boundary

    if any(near(model["full"]["median_steps"], boundary)
           for model in coarse[:2] for boundary in (.95 * limit, 1.05 * limit)) or any(
        near(part, cutoff) for part in partials
    ):
        fine = measure_versions(task, alternative, path, groups, 10)
        _, _, full, partials = fine
    cutoff = .45 * min(limit, full)
    cheap = "yes" if any(part < cutoff and not near(part, cutoff) for part in partials) else (
        "unclear" if any(near(part, cutoff) for part in partials) else "no"
    )
    pressure = "over" if full > 1.05 * limit else "within" if full < .95 * limit else "unclear"
    first = (task.start, min(task.start + 3, task.end))
    plans = {name: base.query(path, "EXPLAIN QUERY PLAN " + variant.rows, first)[0]
             for name, variant in (("original", task), ("year_first", alternative))}
    return {
        "id": task.name, "status": "scored", "key_count": len(keys), "slice_count": len(groups),
        "all_local_matches": True,
        "control_globally_wrong": any(not base.equal(default_result[key], wrong[key]) for key in keys),
        "budget": limit, "full_steps_including_directory": full,
        "fixed_slice_steps_including_directory": partials,
        "full_budget_classification": pressure, "small_fixed_slice": cheap,
        "measurements_100": {"original": coarse[0], "year_first": coarse[1]},
        "measurements_10_if_near": None if fine is None else {"original": fine[0], "year_first": fine[1]},
        "query_plans": plans,
    }


def main():
    provenance, sources = base.read_inputs()
    records = []
    for task in base.TASKS:
        name = "chinook.sqlite" if task.is_chinook else "f1db.sqlite"
        evaluate = base.measure_case if task.is_chinook else revised_case
        try:
            records.append(evaluate(task, sources[name]))
        except (sqlite3.Error, ValueError) as error:
            records.append({"id": task.name, "status": "failed", "error": str(error)})
    guarded = base.resources_ok()
    output = Path(os.environ["ICML_RUN_DIR"]) / "a06-l0-v2.json"
    with output.open("x") as file:
        json.dump({"sqlite_version": sqlite3.sqlite_version, "input_provenance": provenance,
                   "records": records, "within_final_resource_guard": guarded,
                   "decision": base.decide(records) if guarded else "L0_INCONCLUSIVE"}, file, indent=2)
    print(output)


if __name__ == "__main__":
    main()
