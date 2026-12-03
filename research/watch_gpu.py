#!/usr/bin/env python3
"""Record device observations until the first available sample or the wait deadline."""
import json
from datetime import datetime
from pathlib import Path
import subprocess
import time

from run import Gate, gpu_status, lock, now, read


def main():
    root = Path(__file__).resolve().parents[1]
    config = read(root / "PROJECT_CONFIG")
    deadline = datetime.fromisoformat(config["latest_gpu_wait_deadline_utc"].replace("Z", "+00:00"))
    queue = root / ".queue"
    queue.mkdir(exist_ok=True)
    with lock(queue / "observer.lock"), (queue / "gpu-observations.jsonl").open("a", buffering=1) as log:
        while True:
            state = "STOPPED_WAIT_LIMIT"
            detail = {}
            if now() < deadline:
                try:
                    detail = gpu_status(config)
                    state = "AVAILABLE_PREFLIGHT_REQUIRED"
                except (Gate, OSError, ValueError, subprocess.SubprocessError) as exc:
                    state = "WAITING_RESOURCE" if "occupied" in str(exc) else "RESOURCE_QUERY_ERROR"
                    detail = {"reason": str(exc)}
            log.write(json.dumps({"timestamp_utc": now().isoformat(), "state": state, **detail}) + "\n")
            if state in {"AVAILABLE_PREFLIGHT_REQUIRED", "STOPPED_WAIT_LIMIT"}:
                return
            time.sleep(min(config["resource_poll_minutes"] * 60,
                           max(0, (deadline - now()).total_seconds())))


if __name__ == "__main__":
    main()
