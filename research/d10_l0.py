#!/usr/bin/env python3
"""D10 local CPU experiment. All timestamps are wall-clock nanoseconds."""
import hashlib
import heapq
import itertools
import json
import os
from pathlib import Path
import queue
import random
import sqlite3
from dataclasses import asdict, dataclass
from statistics import mean, median
import threading
import time

if __package__:
    from .d10_metrics import analyse
else:
    from d10_metrics import analyse


MS = 1_000_000
TOOLS = ("sqlite", "sha256")
LOADS = (.35, .65, .88)
SEEDS = (104729, 130363, 155921, 181081, 205759, 230003, 253907, 279053)
ROLES = {"record_fcfs": "FCFS", "score_fcfs": "FCFS", "score_sjf": "SJF"}
MODEL_BUCKETS = ((600_000, 2_400_000), (450_000, 1_250_000))
METHODS = ("absolute", "relative", "no_history", "current_queue")
SLOTS = 16
SESSIONS = 48
ROWS = 384_000
MIB = 1 << 20
FILE_BYTES = 48 * MIB
CANDIDATES = {
    "sqlite": (8000, 12000, 18000, 26000, 38000, 56000, 82000, 120000, 160000),
    "sha256": (1 * MIB, 2 * MIB, 3 * MIB, 4 * MIB, 5 * MIB, 6 * MIB,
               8 * MIB, 10 * MIB, 14 * MIB),
}
CAL_REPEATS = 9
WARM_REPEATS = 2
WARM_CONCURRENCY = 4
TARGET_NS = 4 * MS
TIMEOUT_NS = 3_000 * MS
MATRIX_LIMIT_NS = 540_000 * MS
START_LEAD_NS = 12 * MS
SQL = "SELECT SUM(value) FROM payload WHERE id BETWEEN ? AND ?"
CLOCK = time.perf_counter_ns


@dataclass(frozen=True)
class Session:
    id: int
    arrival_ns: int
    model_ns: tuple
    tool_class: int
    slot: int

    def event(self, stage):
        return self.id * 3 + stage


def priority(policy, session, stage, ready):
    rank = 0 if policy == "FCFS" else session.model_ns[stage // 2]
    return rank, ready, session.event(stage)


def workload(seed, average_tool_ns, rho, kind):
    arrival_rng, model_rng, tool_rng, slot_rng = (
        random.Random(f"d10/{seed}/{kind}/{stream}")
        for stream in ("arrival", "model", "tool_class", "tool_slot")
    )
    arrival = 0
    sessions = []
    for session_id in range(SESSIONS):
        labels = tuple(model_rng.choice(bucket) for bucket in MODEL_BUCKETS)
        sessions.append(Session(session_id, arrival, labels, tool_rng.randrange(2),
                                slot_rng.randrange(SLOTS)))
        arrival += max(1, round(arrival_rng.expovariate(rho / average_tool_ns)))
    return sessions


def dump(path, value):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")


def prepare(root):
    root.mkdir()
    db = root / "payload.sqlite"
    with sqlite3.connect(db) as conn:
        conn.execute("CREATE TABLE payload(id INTEGER PRIMARY KEY, value INTEGER NOT NULL)")
        conn.executemany("INSERT INTO payload VALUES (?, ?)", (
            (value, (value * 17 + 13) % 1009) for value in range(1, ROWS + 1)
        ))
    db.read_bytes()  # Populate the shared filesystem cache before opening workers.
    file_path = root / "payload.bin"
    file_path.write_bytes(hashlib.shake_256(b"d10-l0-fixed-payload-v1").digest(FILE_BYTES))
    file_path.read_bytes()
    return {"sqlite": db, "sha256": file_path}


def sql_prefix(count):
    periods, remainder = divmod(count, 1009)
    return periods * (1008 * 1009 // 2) + sum(
        (index * 17 + 13) % 1009 for index in range(1, remainder + 1)
    )


@dataclass(frozen=True)
class Tool:
    kind: str
    path: Path
    short_size: int

    def params(self, tool_class, slot):
        unit = 4096 if self.kind == "sqlite" else MIB
        return slot * unit, self.short_size * (tool_class + 1)

    def open(self):
        if self.kind == "sha256":
            return self.path.open("rb", buffering=0)
        conn = sqlite3.connect(self.path.as_uri() + "?mode=ro", uri=True)
        conn.execute("PRAGMA query_only = ON")
        conn.execute("PRAGMA mmap_size = 67108864")
        return conn

    def execute(self, worker, tool_class, slot):
        offset, size = self.params(tool_class, slot)
        if self.kind == "sqlite":
            return worker.execute(SQL, (offset + 1, offset + size)).fetchone()[0]
        worker.seek(offset)
        data = worker.read(size)
        if len(data) != size:
            raise ValueError("short hash read")
        return hashlib.sha256(data).hexdigest()

    def expected(self, tool_class, slot):
        offset, size = self.params(tool_class, slot)
        if self.kind == "sqlite":
            return sql_prefix(offset + size) - sql_prefix(offset)
        with self.path.open("rb") as stream:
            stream.seek(offset)
            return hashlib.sha256(stream.read(size)).hexdigest()


def tool_calibration(tool):
    samples = [[], []]
    worker = tool.open()
    try:
        for index in range(WARM_REPEATS + CAL_REPEATS):
            slot = (index * 7 + 3) % SLOTS
            for label in (index % 2, 1 - index % 2):
                start = CLOCK()
                value = tool.execute(worker, label, slot)
                elapsed = CLOCK() - start
                if value != tool.expected(label, slot):
                    raise ValueError("tool calibration result mismatch")
                if index >= WARM_REPEATS:
                    samples[label].append(elapsed)
    finally:
        worker.close()
    return samples


def calibrate(paths):
    model = {}
    for planned in itertools.chain.from_iterable(MODEL_BUCKETS):
        samples = []
        for index in range(WARM_REPEATS + CAL_REPEATS):
            start = CLOCK()
            time.sleep(planned / 1e9)
            if index >= WARM_REPEATS:
                samples.append(CLOCK() - start)
        model[planned] = samples
    all_tools, chosen = {}, {}
    for kind, path in paths.items():
        all_tools[kind] = samples = {
            size: tool_calibration(Tool(kind, path, size)) for size in CANDIDATES[kind]
        }
        chosen[kind] = min(samples, key=lambda size: (
            abs(mean(median(bucket) for bucket in samples[size]) - TARGET_NS), size
        ))
    return {"model_samples_ns": model, "tool_samples_ns": all_tools, "chosen": chosen}


class OnlineTrial:
    def __init__(self, sessions, tool, policy, dedicated, expected):
        self.sessions = sessions
        self.tool = tool
        self.policy = policy
        self.expected = expected
        self.changed = threading.Condition()
        self.warm_slots = threading.Semaphore(WARM_CONCURRENCY)
        self.pending_model = []
        self.tools = [queue.PriorityQueue() for _ in (sessions if dedicated else (None,))]
        self.dedicated = dedicated
        self.events = {}
        self.threads = []
        self.errors = []
        self.primed = 0
        self.finished = 0
        self.closed = False
        self.deadline = None

    def submit(self, session, stage, ready):
        event_id = session.event(stage)
        record = {
            "event_id": event_id,
            "session_id": session.id,
            "stage": ("G1", "Tool", "G2")[stage],
            "predecessor_id": event_id - 1 if stage else None,
            "ready_ns": ready,
            "enqueue_ns": CLOCK(),
            "start_ns": None,
            "end_ns": None,
            "result": None,
            "error": None,
            "workload": ({"class": session.tool_class, "slot": session.slot,
                          "offset": self.tool.params(session.tool_class, session.slot)[0],
                          "size": self.tool.params(session.tool_class, session.slot)[1]}
                         if stage == 1 else {"requested_sleep_ns": session.model_ns[stage // 2]}),
        }
        self.events[event_id] = record
        if stage == 1:
            worker = session.id if self.dedicated else 0
            self.tools[worker].put((ready, event_id, session))
        else:
            key = priority(self.policy, session, stage, ready)
            heapq.heappush(self.pending_model, (key, session, stage))
            self.changed.notify_all()

    def complete(self, session, stage, start, end, value, error=None):
        with self.changed:
            if self.closed or end >= self.deadline:
                return
            event = self.events[session.event(stage)]
            event.update(start_ns=start, end_ns=end, result=value, error=error)
            if error:
                self.errors.append(error)
            elif stage == 2:
                self.finished += 1
            else:
                self.submit(session, stage + 1, end)
            self.changed.notify_all()

    def model_worker(self):
        while True:
            with self.changed:
                self.changed.wait_for(lambda: self.pending_model or self.closed)
                if self.closed:
                    return
                _, session, stage = heapq.heappop(self.pending_model)
                start = CLOCK()
                self.events[session.event(stage)]["start_ns"] = start
            duration = session.model_ns[stage // 2]
            time.sleep(duration / 1e9)
            end = CLOCK()
            self.complete(session, stage, start, end, duration)

    def tool_worker(self, incoming):
        worker = None
        try:
            with self.warm_slots:
                with self.changed:
                    if self.closed:
                        return
                worker = self.tool.open()
                for label in range(2):
                    value = self.tool.execute(worker, label, 0)
                    if value != self.expected[label, 0]:
                        raise ValueError("tool warm-up result mismatch")
            with self.changed:
                self.primed += 1
                self.changed.notify_all()
            while True:
                _, _, session = incoming.get()
                if session is None:
                    return
                with self.changed:
                    if self.closed:
                        return
                    start = CLOCK()
                    self.events[session.event(1)]["start_ns"] = start
                value, error = None, None
                try:
                    value = self.tool.execute(worker, session.tool_class, session.slot)
                    end = CLOCK()
                    if value != self.expected[session.tool_class, session.slot]:
                        error = "tool result mismatch"
                except Exception as exc:
                    end = CLOCK()
                    error = repr(exc)
                self.complete(session, 1, start, end, value, error)
        except Exception as exc:
            with self.changed:
                self.errors.append(repr(exc))
                self.changed.notify_all()
        finally:
            if worker is not None:
                worker.close()

    def launch(self, target, *args):
        thread = threading.Thread(target=target, args=args, daemon=True)
        thread.start()
        self.threads.append(thread)

    def run(self):
        began = CLOCK()
        deadline = self.deadline = began + TIMEOUT_NS
        self.launch(self.model_worker)
        for incoming in self.tools:
            self.launch(self.tool_worker, incoming)

        with self.changed:
            while self.primed < len(self.tools) and not self.errors:
                remaining = deadline - CLOCK()
                if remaining <= 0:
                    self.errors.append("worker warm-up timed out")
                    break
                self.changed.wait(remaining / 1e9)
            origin = CLOCK() + START_LEAD_NS
            index = 0
            while self.finished < len(self.sessions) and not self.errors:
                now = CLOCK()
                if now >= deadline:
                    break
                while index < len(self.sessions) and origin + self.sessions[index].arrival_ns <= now:
                    self.submit(self.sessions[index], 0, now)
                    index += 1
                next_event = deadline
                if index < len(self.sessions):
                    next_event = min(next_event, origin + self.sessions[index].arrival_ns)
                self.changed.wait(max(0, next_event - CLOCK()) / 1e9)
            timed_out = self.finished != len(self.sessions) and CLOCK() >= deadline
            self.closed = True
            self.changed.notify_all()

        for incoming in self.tools:
            incoming.put((-1, -1, None))
        join_deadline = CLOCK() + 100 * MS
        for thread in self.threads:
            thread.join(max(0, join_deadline - CLOCK()) / 1e9)
        worker_active = any(thread.is_alive() for thread in self.threads)
        if worker_active:
            self.errors.append("worker still active after cancellation")
        completed = self.finished == len(self.sessions)
        status = "timeout" if timed_out else "failed" if self.errors else "ok"
        if not completed and status == "ok":
            raise RuntimeError("trial ended without a completion, error or timeout")
        return {"origin_ns": origin, "began_ns": began, "deadline_ns": deadline,
                "status": status, "errors": self.errors, "worker_active": worker_active,
                "finished_sessions": self.finished, "expected_events": 3 * len(self.sessions),
                "right_censored_sessions": [session.id for session in self.sessions
                                            if self.events.get(session.event(2), {}).get("end_ns") is None],
                "missing_events": sorted(set(range(3 * len(self.sessions))) - self.events.keys()),
                "events": sorted(self.events.values(), key=lambda event: event["event_id"])}


def replay(sessions, policy, method, record, model_ns, tool_ns, dedicated=False):
    """Run a common discrete-event model, with only the tool rule varied."""
    if method not in METHODS:
        raise ValueError(f"unknown tool rule {method}")
    event_heap = [(session.arrival_ns, session.event(0), "ready") for session in sessions]
    heapq.heapify(event_heap)
    indexed = {session.id: session for session in sessions}
    model_queue = []
    tool_free = 0
    model_busy = False
    completed, clipped = {}, 0
    while event_heap:
        now = event_heap[0][0]
        while event_heap and event_heap[0][0] == now:
            _, event_id, event_type = heapq.heappop(event_heap)
            session = indexed[event_id // 3]
            stage = event_id % 3
            if event_type == "ready":
                heapq.heappush(model_queue, (priority(policy, session, stage, now), session, stage))
            elif stage == 1:
                heapq.heappush(event_heap, (now, session.event(2), "ready"))
            else:
                model_busy = False
                if stage == 2:
                    completed[session.id] = now
                    continue
                tool_id = session.event(1)
                if method == "absolute":
                    fixed_end = record[tool_id]["end_ns"]
                    clipped += int(fixed_end < now)
                    tool_end = max(now, fixed_end)
                elif method == "relative":
                    tool_end = now + record[tool_id]["end_ns"] - record[event_id]["end_ns"]
                else:
                    duration = tool_ns[session.tool_class]
                    tool_end = now + duration
                    if method == "current_queue" and not dedicated:
                        tool_end = max(now, tool_free) + duration
                        tool_free = tool_end
                heapq.heappush(event_heap, (tool_end, tool_id, "end"))
        if model_queue and not model_busy:
            _, session, stage = heapq.heappop(model_queue)
            done = now + model_ns[session.model_ns[stage // 2]]
            heapq.heappush(event_heap, (done, session.event(stage), "end"))
            model_busy = True
    return {"completions_ns": completed, "clip_count": clipped}


def schedule(tool_ns):
    trials = []
    for seed in SEEDS:  # Complete the first six seeds across all cells first.
        for kind in TOOLS:
            for rho, dedicated in [(load, False) for load in LOADS] + [(.65, True)]:
                order = list(ROLES)
                random.Random(f"d10/{seed}/{kind}/{rho}/{dedicated}/roles").shuffle(order)
                sessions = workload(seed, mean(tool_ns[kind]), rho, kind)
                trials.append({"tool": kind, "rho": rho, "dedicated": dedicated, "seed": seed,
                               "roles": order, "sessions": [asdict(session) for session in sessions]})
    return trials


def load_raw(trials_path, events_path):
    with trials_path.open(encoding="utf-8") as stream:
        records = [dict(json.loads(line), events=[]) for line in stream]
    indexed = {(record["case_id"], record["run_slot"]): record for record in records}
    with events_path.open(encoding="utf-8") as stream:
        for line in stream:
            event = json.loads(line)
            indexed[event["case_id"], event["run_slot"]]["events"].append(event)
    return records


def main():
    run_dir = Path(os.environ["ICML_RUN_DIR"]).resolve()
    began = CLOCK()
    paths = prepare(run_dir / "d10-fixtures")
    calibration = calibrate(paths)
    dump(run_dir / "d10-calibration.json", calibration)
    model_ns = {key: round(median(samples))
                for key, samples in calibration["model_samples_ns"].items()}
    tool_ns = {
        kind: [round(median(values)) for values in calibration["tool_samples_ns"][kind][size]]
        for kind, size in calibration["chosen"].items()
    }
    trials = schedule(tool_ns)
    tools = {kind: Tool(kind, paths[kind], size) for kind, size in calibration["chosen"].items()}
    expected = {kind: {(label, slot): tool.expected(label, slot)
                       for label in range(2) for slot in range(SLOTS)}
                for kind, tool in tools.items()}
    dump(run_dir / "d10-frozen.json", {
        "seeds": SEEDS, "rho": LOADS, "tools": TOOLS, "roles": ROLES, "trials": trials,
        "chosen_size": calibration["chosen"], "model_ns": model_ns, "tool_ns": tool_ns,
        "role_assignment": "predefined by slot, applied to scores after the raw event file is closed",
        "clock": "time.perf_counter_ns", "run_timeout_ns": TIMEOUT_NS,
        "model_input_buckets_ns": MODEL_BUCKETS, "tool_size_candidates": CANDIDATES,
        "calibration_target_average_medians_ns": TARGET_NS, "calibration_repeats": CAL_REPEATS,
        "calibration_warmup_repeats": WARM_REPEATS, "calibration_strata": ["short", "long"],
        "source_sha256": {filename: hashlib.sha256(Path(__file__).with_name(filename).read_bytes()).hexdigest()
                          for filename in ("d10_l0.py", "d10_metrics.py")},
        "pool_capacity": SESSIONS, "pool_selection": "one warmed worker per session",
        "warm_concurrency_cap": WARM_CONCURRENCY,
        "isolated_tool_median_ns": {
            kind: median(itertools.chain.from_iterable(calibration["tool_samples_ns"][kind][size]))
            for kind, size in calibration["chosen"].items()
        },
        "shared_capacity": 1, "primary_tool": "sqlite",
        "external_arrivals": "exponential; first at zero; independent of work labels",
        "work_labels": "independent draws, short and long equally likely",
        "schedule_cutoff_ns": MATRIX_LIMIT_NS,
        "fixtures_sha256": {key: hashlib.sha256(path.read_bytes()).hexdigest()
                            for key, path in paths.items()},
        "expected": {kind: [[list(key), value] for key, value in values.items()]
                     for kind, values in expected.items()},
    })
    events_path = run_dir / "d10-events.jsonl"
    trials_path = run_dir / "d10-trials.jsonl"
    executed = 0
    stop_requested = False
    with events_path.open("x", encoding="utf-8", buffering=1) as events, \
            trials_path.open("x", encoding="utf-8", buffering=1) as trial_log:
        for case_id, case in enumerate(trials):
            if stop_requested or CLOCK() - began >= MATRIX_LIMIT_NS:
                break
            kind = case["tool"]
            sessions = [Session(**spec) for spec in case["sessions"]]
            for slot, role in enumerate(case["roles"]):
                context = {"case_id": case_id, "run_slot": slot, "policy": ROLES[role],
                           "seed": case["seed"], "tool": kind, "rho": case["rho"],
                           "dedicated": case["dedicated"]}
                result = OnlineTrial(sessions, tools[kind], ROLES[role], case["dedicated"],
                                     expected[kind]).run()
                for event in result.pop("events"):
                    events.write(json.dumps({**context, **event}) + "\n")
                trial_log.write(json.dumps({**context, **result}) + "\n")
                executed += 1
                if result["worker_active"]:
                    stop_requested = True
                    break
    raw = load_raw(trials_path, events_path)
    dump(run_dir / "d10-summary.json", analyse(trials, raw, model_ns, tool_ns, replay, METHODS, Session))
    print(f"D10 CPU run retained {executed} / {len(trials) * len(ROLES)} online trial records.",
          flush=True)


if __name__ == "__main__":
    main()
