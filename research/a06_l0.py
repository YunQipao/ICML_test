#!/usr/bin/env python3
"""Measure fixed A06 feasibility cases without evaluating a slice selector."""
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import resource
import sqlite3
from statistics import median
from time import monotonic


ROOT = Path(__file__).resolve().parents[1]
C_LIMIT, F_LIMIT = 30_000, 120_000
MAX_RSS = 256 << 20
DEADLINE = monotonic() + 60


@dataclass
class Task:
    name: str
    full: str
    mutant: str
    rows: str
    mode: str
    directory: str = ""
    start: int = 0
    end: int = 0

    @property
    def is_chinook(self):
        return bool(self.directory)


CUSTOMERS = "SELECT CustomerId FROM Customer ORDER BY CustomerId"
GENRES = "SELECT GenreId FROM Genre ORDER BY GenreId"
DATES = "InvoiceDate >= '2010-01-01' AND InvoiceDate < '2013-01-01'"
TOTAL = "CAST(ROUND(Invoice.Total*100) AS INTEGER)"
RACE_JOIN = "JOIN race ON race_id = race.id"
POINTS = "COALESCE(CAST(ROUND(points*100) AS INTEGER),0)"
TASKS = [
    Task("C01",
         f"SELECT CustomerId, COUNT(*) FROM Invoice WHERE {DATES} GROUP BY CustomerId",
         f"SELECT CustomerId, COUNT(*) FROM Invoice WHERE {DATES.replace('2013-01-01','2012-12-01')} GROUP BY CustomerId",
         "SELECT CustomerId, InvoiceDate FROM Invoice WHERE CustomerId IN ({keys})",
         "count_date", CUSTOMERS),
    Task("C02",
         f"SELECT CustomerId, SUM({TOTAL}) FROM Invoice GROUP BY CustomerId",
         f"SELECT CustomerId, SUM({TOTAL}) FROM Invoice JOIN InvoiceLine ON Invoice.InvoiceId=InvoiceLine.InvoiceId GROUP BY CustomerId",
         "SELECT CustomerId, Total FROM Invoice WHERE CustomerId IN ({keys})", "integer_sum", CUSTOMERS),
    Task("C04",
         "SELECT GenreId, 1.0*COUNT(Composer)/COUNT(*) FROM Track GROUP BY GenreId",
         "SELECT GenreId, 1.0*COUNT(*)/COUNT(*) FROM Track GROUP BY GenreId",
         "SELECT GenreId, Composer FROM Track WHERE GenreId IN ({keys})", "nonnull_ratio", GENRES),
    Task("F02",
         f"SELECT year, COUNT(DISTINCT driver_id) FROM race_result {RACE_JOIN} WHERE year BETWEEN 2000 AND 2025 GROUP BY year",
         f"SELECT year, COUNT(*) FROM race_result {RACE_JOIN} WHERE year BETWEEN 2000 AND 2025 GROUP BY year",
         f"SELECT year, driver_id FROM race_data {RACE_JOIN} WHERE type='RACE_RESULT' AND year BETWEEN ? AND ?",
         "distinct", start=2000, end=2025),
    Task("F03",
         f"SELECT year, SUM({POINTS}) FROM race_result {RACE_JOIN} WHERE year BETWEEN 1950 AND 2025 GROUP BY year",
         f"SELECT year, SUM({POINTS}) FROM (SELECT race_id,points FROM race_result UNION ALL SELECT race_id,points FROM sprint_race_result) {RACE_JOIN} WHERE year BETWEEN 1950 AND 2025 GROUP BY year",
         f"SELECT year, race_points FROM race_data {RACE_JOIN} WHERE type='RACE_RESULT' AND year BETWEEN ? AND ?",
         "integer_sum", start=1950, end=2025),
    Task("F06",
         f"SELECT year, 1.0*COUNT(q3_millis)/COUNT(*) FROM qualifying_result {RACE_JOIN} WHERE year BETWEEN 2006 AND 2025 GROUP BY year",
         f"SELECT year, 1.0*COUNT(q2_millis)/COUNT(*) FROM qualifying_result {RACE_JOIN} WHERE year BETWEEN 2006 AND 2025 GROUP BY year",
         f"SELECT year, qualifying_q3_millis FROM race_data {RACE_JOIN} WHERE type='QUALIFYING_RESULT' AND year BETWEEN ? AND ?",
         "nonnull_ratio", start=2006, end=2025),
]


def resources_ok():
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if os.uname().sysname != "Darwin":
        rss *= 1024
    return monotonic() < DEADLINE and rss <= MAX_RSS


def query(path, statement, parameters=(), granularity=100):
    if not resources_ok():
        raise ValueError("Overall resource limit before query")
    db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, cached_statements=0)
    try:
        for pragma in ("query_only=ON", "mmap_size=0", "cache_size=-2048", "threads=0"):
            db.execute("PRAGMA " + pragma)
        start = monotonic()
        ticks = 0

        def progress():
            nonlocal ticks
            ticks += 1
            return monotonic() - start >= 2 or not resources_ok()

        db.set_progress_handler(progress, granularity)
        rows = db.execute(statement, parameters).fetchall()
        if monotonic() - start >= 2 or not resources_ok():
            raise ValueError("Query or overall resource limit after materialization")
        return rows, {"approx_vdbe_steps": ticks * granularity, "query_wall_seconds": monotonic() - start}
    finally:
        db.close()


def local_statement(task, keys):
    if task.is_chinook:
        return task.rows.format(keys=",".join("?" for _ in keys)), keys
    return task.rows, (keys[0], keys[-1])


def aligned(keys, rows, null_empty):
    default = None if null_empty else 0
    materialized = dict(rows)
    if len(materialized) != len(rows):
        raise ValueError("The aggregate returned duplicate keys")
    return {key: materialized.get(key, default) for key in keys}


def reduce_rows(task, keys, rows):
    grouped = defaultdict(list)
    for key, value in rows:
        grouped[key].append(value)
    results = {}
    for key in keys:
        values = grouped[key]
        present = [value for value in values if value is not None]
        if task.mode == "count_date":
            answer = sum("2010-01-01" <= value < "2013-01-01" for value in present)
        elif task.mode == "integer_sum":
            answer = sum(int((Decimal(str(value)) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
                         for value in present)
        elif task.mode == "distinct":
            answer = len(set(present))
        else:
            answer = len(present) / len(values) if values else None
        results[key] = answer
    return results


def equal(left, right):
    if isinstance(left, float) and isinstance(right, float):
        return abs(left - right) <= 1e-10 + 1e-10 * abs(right)
    return left == right


def measure(path, spec, granularity, task=None, keys=None):
    observations = []
    for _ in range(3):
        rows, stats = query(path, *spec, granularity)
        if task is not None:
            start = monotonic()
            reduce_rows(task, keys, rows)
            stats["python_reduction_seconds"] = monotonic() - start
        observations.append(stats)
    return {"granularity": granularity, "trials": observations,
            "median_steps": median(stats["approx_vdbe_steps"] for stats in observations)}


def cases(task, path, slices, granularity):
    directory = measure(path, (task.directory, ()), granularity) if task.is_chinook else None
    full = measure(path, (task.full, ()), granularity)
    probes = []
    for index in sorted({0, (len(slices) - 1) // 2, len(slices) - 1}):
        group = slices[index]
        probes.append({"slice_index": index, **measure(path, local_statement(task, group),
                                                      granularity, task, group)})
    return {"directory": directory, "full": full, "probes": probes}


def measure_case(task, path):
    keys = ([key for (key,) in query(path, task.directory)[0]]
            if task.is_chinook else list(range(task.start, task.end + 1)))
    width = math.ceil(len(keys) / 12) if task.is_chinook else 4
    slices = [keys[index:index + width] for index in range(0, len(keys), width)]
    a = aligned(keys, query(path, task.full)[0], task.mode == "nonnull_ratio")
    b = aligned(keys, query(path, task.mutant)[0], task.mode == "nonnull_ratio")
    local = {}
    for group in slices:
        raw, _ = query(path, *local_statement(task, group))
        local.update(reduce_rows(task, group, raw))
    metrics = cases(task, path, slices, 100)
    limit = C_LIMIT if task.is_chinook else F_LIMIT

    def cost(trials):
        directory = (trials["directory"] or {}).get("median_steps", 0)
        total = trials["full"]["median_steps"] + directory
        parts = [probe["median_steps"] + directory for probe in trials["probes"]]
        return total, parts

    def near(value, boundary):
        return abs(value - boundary) <= .05 * boundary

    full, partials = cost(metrics)
    cutoff = .45 * min(limit, full)
    repeated = None
    if any(near(full, bound) for bound in (.95 * limit, 1.05 * limit)) or any(
        near(partial, cutoff) for partial in partials
    ):
        repeated = cases(task, path, slices, 10)
        full, partials = cost(repeated)
        cutoff = .45 * min(limit, full)
    pressure = "over" if full > 1.05 * limit else "within" if full < .95 * limit else "unclear"
    cheap = "yes" if any(p < cutoff and not near(p, cutoff) for p in partials) else (
        "unclear" if any(near(p, cutoff) for p in partials) else "no"
    )
    return {
        "id": task.name, "status": "scored", "key_count": len(keys), "slice_count": len(slices),
        "all_local_matches": all(equal(local[key], a[key]) for key in keys),
        "control_globally_wrong": any(not equal(a[key], b[key]) for key in keys),
        "budget": limit, "full_steps_including_directory": full,
        "fixed_slice_steps_including_directory": partials,
        "full_budget_classification": pressure,
        "small_fixed_slice": cheap,
        "measurements_100": metrics, "measurements_10_if_near": repeated,
    }


def read_inputs():
    provenance = json.loads((ROOT / "research/sql_input_provenance.json").read_bytes())
    paths = {}
    for name in ("chinook.sqlite", "f1db.sqlite"):
        path = ROOT / "data/sql" / name
        hasher = sha256()
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1 << 20), b""):
                if not resources_ok():
                    raise ValueError("Resource limit during hashing")
                hasher.update(block)
        if hasher.hexdigest() != provenance[name]["sha256"]:
            raise ValueError(f"Hash mismatch for {name}")
        paths[name] = path
    return provenance, paths


def decide(rows):
    complete = [row for row in rows if row["status"] == "scored"]
    correct = [row for row in complete if row["control_globally_wrong"]]
    pressure = [row for row in complete if row["full_budget_classification"] == "over"]
    cheap = [row for row in pressure if row["small_fixed_slice"] == "yes"]
    checkable = len(complete) == 6 and len(correct) >= 5 and all(row["all_local_matches"] for row in rows)
    if checkable and len(pressure) >= 3 and {row["id"][0] for row in cheap} == {"C", "F"}:
        return "L0_PASS"
    could_be_over = [row for row in rows if row.get("full_budget_classification") != "within"]
    could_be_cheap = [row for row in could_be_over if row.get("small_fixed_slice") != "no"]
    if checkable and (len(could_be_over) < 3 or {row["id"][0] for row in could_be_cheap} != {"C", "F"}):
        return "L0_STOP_COST_PRESSURE"
    return "L0_INCONCLUSIVE"


def main():
    provenance, sources = read_inputs()
    results = []
    for task in TASKS:
        name = "chinook.sqlite" if task.is_chinook else "f1db.sqlite"
        try:
            results.append(measure_case(task, sources[name]))
        except (sqlite3.Error, ValueError) as error:
            results.append({"id": task.name, "status": "failed", "error": str(error)})
    guarded = resources_ok()
    output = Path(os.environ["ICML_RUN_DIR"]) / "a06-l0.json"
    with output.open("x") as file:
        json.dump({"sqlite_version": sqlite3.sqlite_version, "input_provenance": provenance,
                   "records": results, "within_final_resource_guard": guarded,
                   "decision": decide(results) if guarded else "L0_INCONCLUSIVE"}, file, indent=2)
    print(output)


if __name__ == "__main__":
    main()
