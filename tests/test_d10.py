import hashlib
from pathlib import Path
from statistics import mean
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from research import d10_l0 as experiment
from research import d10_metrics as metrics


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.inputs = [
            experiment.Session(0, 0, (2, 1), 0, 0),
            experiment.Session(1, 0, (1, 1), 1, 0),
        ]
        self.record = {0: {"end_ns": 2}, 1: {"end_ns": 4},
                       3: {"end_ns": 3}, 4: {"end_ns": 14}}

    def case(self, policy, method, dedicated=False):
        return experiment.replay(self.inputs, policy, method, self.record,
                                 {1: 1, 2: 2}, [2, 10], dedicated=dedicated)

    def test_preregistered_hand_calculation(self):
        self.assertEqual(self.case("FCFS", "current_queue")["completions_ns"], {0: 5, 1: 15})
        self.assertEqual(self.case("SJF", "current_queue")["completions_ns"], {0: 14, 1: 12})
        for method, expected in (("current_queue", 13), ("relative", 9.5), ("no_history", 9)):
            self.assertEqual(mean(self.case("SJF", method)["completions_ns"].values()), expected)
        self.assertEqual(self.case("SJF", "no_history"), self.case("SJF", "current_queue", True))

    def test_absolute_completion_is_causally_clipped(self):
        self.record[1] = {"end_ns": 2}
        result = self.case("SJF", "absolute")
        self.assertEqual(result["clip_count"], 1)
        self.assertEqual(result["completions_ns"][0], 4)

    def test_ties_use_event_id_and_records_fit_fixed_design(self):
        inputs = experiment.workload(experiment.SEEDS[0], 4_000_000, .65, "sqlite")
        self.assertEqual(len(inputs), 48)
        self.assertEqual(inputs, experiment.workload(experiment.SEEDS[0], 4_000_000, .65, "sqlite"))
        self.assertNotEqual(inputs, experiment.workload(experiment.SEEDS[0], 4_000_000, .65, "sha256"))
        trials = experiment.schedule({kind: [3_000_000, 5_000_000] for kind in experiment.TOOLS})
        self.assertEqual(len(trials), 64)
        self.assertEqual(len([trial for trial in trials if trial["dedicated"]]), 16)
        self.assertEqual(trials[1]["sessions"], trials[3]["sessions"])
        self.assertTrue(all(set(trial["roles"]) == set(experiment.ROLES) for trial in trials))


class ToolTests(unittest.TestCase):
    def test_small_read_only_sqlite_fixture(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "test.sqlite"
            with sqlite3.connect(path) as conn:
                conn.execute("CREATE TABLE payload(id INTEGER PRIMARY KEY, value INTEGER)")
                conn.executemany("INSERT INTO payload VALUES (?, ?)",
                                 [(i, (i * 17 + 13) % 1009) for i in range(1, 5001)])
            tool = experiment.Tool("sqlite", path, 29)
            read_only = tool.open()
            try:
                self.assertEqual(tool.execute(read_only, 1, 1), tool.expected(1, 1))
                with self.assertRaises(sqlite3.OperationalError):
                    read_only.execute("DROP TABLE payload")
            finally:
                read_only.close()

    def test_actual_hash_and_causal_thread_events(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "test.bin"
            path.write_bytes(b"abcd")
            tool = experiment.Tool("sha256", path, 2)
            expected = {(0, 0): hashlib.sha256(b"ab").hexdigest(),
                        (1, 0): hashlib.sha256(b"abcd").hexdigest()}
            sessions = [experiment.Session(i, 0, (600_000, 450_000), i, 0) for i in range(2)]
            for pool in (False, True):
                trace = experiment.OnlineTrial(sessions, tool, "FCFS", pool, expected).run()
                self.assertEqual(trace["status"], "ok")
                self.assertEqual(trace["finished_sessions"], 2)
                self.assertEqual(trace["right_censored_sessions"], [])
                for event in trace["events"]:
                    self.assertLessEqual(event["ready_ns"], event["enqueue_ns"])
                    self.assertLessEqual(event["enqueue_ns"], event["start_ns"])
                    self.assertLessEqual(event["start_ns"], event["end_ns"])
                    prior = event["predecessor_id"]
                    if prior is not None:
                        self.assertEqual(trace["events"][prior]["end_ns"], event["ready_ns"])
                self.assertEqual(trace["events"][1]["result"], expected[0, 0])
                self.assertEqual(trace["events"][4]["result"], expected[1, 0])
                metrics.online_summary(trace, [sessions[0], experiment.Session(1, 1, (600_000, 450_000), 1, 0)],
                                       {600_000: 600_000, 450_000: 450_000}, (100, 200))

    def test_deadline_retains_all_censored_sessions(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "test.bin"
            path.write_bytes(b"abcd")
            tool = experiment.Tool("sha256", path, 2)
            expected = {(label, 0): tool.expected(label, 0) for label in range(2)}
            sessions = [experiment.Session(0, 10**9, (600_000, 450_000), 0, 0)]
            with patch.object(experiment, "TIMEOUT_NS", 30 * experiment.MS):
                raw = experiment.OnlineTrial(sessions, tool, "FCFS", False, expected).run()
            self.assertEqual(raw["status"], "timeout")
            self.assertEqual(raw["missing_events"], [0, 1, 2])
            self.assertEqual(raw["right_censored_sessions"], [0])

    def test_failed_role_remains_visible_and_is_not_scored(self):
        case = {"seed": 3, "roles": ["record_fcfs", "score_fcfs", "score_sjf"]}
        output = metrics.seed_summary(case, {0: {"status": "failed", "errors": ["test"],
                                                "finished_sessions": 0,
                                                "missing_events": [0, 1, 2],
                                                "right_censored_sessions": [0]}},
                                      [], {}, [], None, ())
        self.assertEqual(output["trial_status"]["record_fcfs"]["status"], "failed")
        self.assertEqual(output["trial_status"]["score_sjf"]["status"], "not_run")
        self.assertNotIn("online_delta_ns", output)


if __name__ == "__main__":
    unittest.main()
