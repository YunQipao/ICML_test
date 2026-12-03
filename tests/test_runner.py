import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "research"))
import run


class RunnerChecks(unittest.TestCase):
    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.addCleanup(self.scratch.cleanup)
        self.root = Path(self.scratch.name).resolve()
        self.config = run.read(PROJECT / "PROJECT_CONFIG")
        self.config["exploration_deadline_utc"] = "2099-01-01T00:00:00Z"
        self.config["latest_gpu_wait_deadline_utc"] = "2099-01-01T00:00:00Z"
        self.config["active_server_runner_path"] = str(self.root)
        (self.root / "PROJECT_CONFIG").write_text(json.dumps(self.config))
        self.payload = self.root / "payload.py"
        self.payload.write_text(
            "import os\nfrom pathlib import Path\n"
            "assert os.environ['CUDA_VISIBLE_DEVICES'] == ''\n"
            "(Path(os.environ['ICML_RUN_DIR'])/'raw.json').write_text(os.environ['ICML_TASK_SEED'])\n"
        )
        self.m = self.root / "m.json"
        self.a = self.root / "a.json"

    def prepare(self, device="cpu"):
        self.m.write_text(json.dumps({
            "device": device, "wall_seconds": 10, "seed": 31, "designer": "D", "engineer": "E",
            "command": [sys.executable, "payload.py"], "inputs": {"payload.py": run.digest(self.payload)},
            "required_outputs": ["raw.json"],
        }))
        self.a.write_text(json.dumps({
            "decision": "GO", "reviewer": "R", "manifest_sha256": run.digest(self.m),
        }))

    def invoke(self):
        return subprocess.run(
            [sys.executable, str(PROJECT / "research/run.py"), "run", "--root", str(self.root),
             "--manifest", str(self.m), "--approval", str(self.a)],
            check=True, capture_output=True, text=True,
        ).stdout

    def test_cpu_completion_dedup_and_recovery(self):
        self.prepare()
        self.assertIn("COMPLETED", self.invoke())
        self.assertIn("SKIP_COMPLETED", self.invoke())
        (attempt,) = run.attempts_for(self.root)
        self.assertEqual((attempt / "raw.json").read_text(), "31")
        self.assertEqual(run.read(attempt / "finished.json")["status"], "COMPLETED")

    def test_stale_approval_rejected(self):
        self.prepare()
        self.m.write_text(self.m.read_text() + "\n")
        with self.assertRaisesRegex(run.Gate, "approval"):
            run.execute(self.root, self.m, self.a, False)
        self.assertEqual(run.attempts_for(self.root), [])

    def test_gpu_foreign_pid_blocks(self):
        device = self.config["gpu_device_uuid"]
        with patch.object(run, "smi", side_effect=[
            [(device, self.config["gpu_name"], "40960", "4", "1")],
            [(device, str(os.getpid()), "4")],
        ]):
            with self.assertRaisesRegex(run.Gate, "occupied"):
                run.gpu_status(self.config)

    def test_gpu_race_detected_after_acquiring_lock(self):
        self.prepare("gpu")
        with patch.object(run.shutil, "which", return_value=None), patch.object(
            run, "gpu_status", side_effect=[{}, run.Gate("occupied after lock")]
        ) as probe, patch.object(run.sp, "Popen") as launch:
            with self.assertRaisesRegex(run.Gate, "after lock"):
                run.execute(self.root, self.m, self.a, False)
            self.assertEqual(probe.call_count, 2)
            launch.assert_not_called()

    def test_interrupted_attempt_is_not_relaunched(self):
        self.prepare()
        previous = self.root / "runs" / run.digest(self.m) / "stale"
        previous.mkdir(parents=True)
        (previous / "started.json").write_text('{"device":"cpu"}')
        with self.assertRaisesRegex(run.Gate, "finalized"):
            run.execute(self.root, self.m, self.a, True)

    def test_lock_is_exclusive(self):
        target = self.root / "example.lock"
        with run.lock(target), self.assertRaisesRegex(run.Gate, "WAITING_LOCK"):
            with run.lock(target):
                self.fail("Competing lock was admitted")


if __name__ == "__main__":
    unittest.main()
