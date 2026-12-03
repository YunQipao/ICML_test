#!/usr/bin/env python3
"""Run approved, content-addressed task manifests and retain each attempt."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import resource
import shutil
import signal
import subprocess as sp
import time
import uuid


class Gate(Exception):
    pass


def now():
    return datetime.now(timezone.utc)


def read(path):
    return json.loads(path.read_text())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_new(path, value):
    # The hard link publishes only a complete record and never replaces it.
    temp = path.with_name(f".{path.name}.{uuid.uuid4().hex}")
    try:
        with temp.open("x") as stream:
            json.dump(value, stream, indent=2, ensure_ascii=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temp, path)
        fd = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    finally:
        temp.unlink(missing_ok=True)


@contextmanager
def lock(path):
    with path.open("a") as stream:
        try:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise Gate(f"WAITING_LOCK {path.name}") from exc
        yield


def checked_path(root, relative, is_file=True):
    path = (root / relative).resolve()
    if root not in path.parents or (is_file and not path.is_file()):
        raise Gate(f"Invalid project path {relative}")
    return path


def verify_inputs(root, mapping):
    if not mapping:
        raise Gate("Include data/configuration and code hashes")
    for relative, expected in mapping.items():
        path = checked_path(root, relative)
        if digest(path) != expected:
            raise Gate(f"Input changed: {relative}")


def smi(field):
    completed = sp.run(
        ["nvidia-smi", field, "--format=csv,noheader,nounits"],
        check=True, text=True, capture_output=True, timeout=4,
    )
    return [tuple(item.strip() for item in line.split(","))
            for line in completed.stdout.splitlines() if line.strip()]


def gpu_status(config, group=None):
    allowed = config["gpu_device_uuid"]
    devices = [row for row in smi("--query-gpu=uuid,name,memory.total,memory.used,utilization.gpu")
               if row[0] == allowed]
    if len(devices) != 1:
        raise Gate("GPU UUID unavailable or ambiguous")
    _, model, total, used, utilization = devices[0]
    if model != config["gpu_name"] or int(total) != 40960:
        raise Gate("GPU identity does not match the authorization")
    apps = smi("--query-compute-apps=gpu_uuid,pid,used_gpu_memory")
    targets = [(int(pid), int(mem)) for device, pid, mem in apps if device == allowed]
    strangers = []
    for pid, _ in targets:
        try:
            if group is not None and os.getpgid(pid) == group:
                continue
        except ProcessLookupError:
            pass
        strangers.append(pid)
    if strangers or (not targets and (int(used) > 128 or int(utilization) > 0)):
        raise Gate("WAITING_RESOURCE: authorized GPU is occupied")
    return {"used_mib": int(used), "utilization_percent": int(utilization),
            "project_processes": len(targets)}


def budget(config, attempts):
    spent = 0
    for parent in attempts:
        start = read(parent / "started.json")
        if start["device"] != "gpu":
            continue
        end = parent / "finished.json"
        spent += (read(end)["wall_seconds"] if end.exists() else
                  start["wall_seconds_reserved"])
    cutoff = datetime.fromisoformat(config["exploration_deadline_utc"].replace("Z", "+00:00"))
    return min(config["max_gpu_hours"] * 3600 - spent, (cutoff - now()).total_seconds())


def attempts_for(root):
    return sorted(p.parent for p in root.glob("runs/*/*/started.json"))


def stop_owned(process):
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    signal.signal(signal.SIGHUP, signal.SIG_IGN)
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    try:
        process.wait(timeout=3)
    except sp.TimeoutExpired:
        pass
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    process.wait(timeout=3)


def sample(root, group):
    stats = {}
    try:
        output = sp.run(["ps", "-axo", "pgid=,pcpu=,rss="], check=True,
                        capture_output=True, text=True, timeout=3).stdout
    except (OSError, sp.SubprocessError):
        return {"disk_free_bytes": shutil.disk_usage(root).free,
                "live_process_metrics": "unavailable"}
    own = [line.split()[1:] for line in output.splitlines()
           if line.split() and line.split()[0] == str(group)]
    stats["process_group_cpu_percent"] = sum(float(cpu) for cpu, _ in own)
    stats["process_group_rss_kib"] = sum(int(rss) for _, rss in own)
    stats["disk_free_bytes"] = shutil.disk_usage(root).free
    return stats


def on_signal(signum, _frame):
    raise InterruptedError(signal.Signals(signum).name)


def execute(root, manifest_path, approval_path, retry):
    config = read(root / "PROJECT_CONFIG")
    task = read(manifest_path)
    approval = read(approval_path)
    task_id = digest(manifest_path)
    designer = task["designer"]
    if (approval["manifest_sha256"] != task_id or approval["decision"] != "GO"
            or approval["reviewer"] in (designer, task["engineer"]) or not approval["reviewer"]):
        raise Gate("Independent preregistration approval is missing or does not match")
    if task["device"] not in {"cpu", "gpu"}:
        raise Gate("Unknown device configuration")
    duration = task["wall_seconds"]
    if not isinstance(duration, int) or isinstance(duration, bool) or duration < 1:
        raise Gate("Specify a positive wall_seconds")
    if not isinstance(task["seed"], int) or not task["command"] or not all(
        isinstance(arg, str) for arg in task["command"]
    ):
        raise Gate("Specify a seed and argument list")
    verify_inputs(root, task["inputs"])
    # Reserve bounded probes and teardown in addition to execution time.
    reservation = duration + 30
    gpu = task["device"] == "gpu"
    queue = root / ".queue"
    queue.mkdir(exist_ok=True)
    lock_name = "authorized-a100.lock" if gpu else "cpu.lock"
    if gpu:
        if root != Path(config["active_server_runner_path"]).resolve():
            raise Gate("GPU task is outside the authorized server runtime path")
        if shutil.which("squeue") or shutil.which("sbatch"):
            raise Gate("Use the site Slurm allocation")
        if now() >= datetime.fromisoformat(
            config["latest_gpu_wait_deadline_utc"].replace("Z", "+00:00")
        ) and not (queue / "gpu-first-ready.json").is_file():
            raise Gate("STOPPED: GPU wait deadline")
        gpu_status(config)
    with lock(queue / lock_name):
        if gpu:
            gpu_first_check_after_lock = gpu_status(config)
        with lock(queue / "admission.lock"):
            verify_inputs(root, task["inputs"])
            attempts = attempts_for(root)
            previous = [attempt for attempt in attempts if attempt.parent.name == task_id]
            if any((attempt / "finished.json").exists()
                   and read(attempt / "finished.json")["status"] == "COMPLETED" for attempt in previous):
                return "SKIP_COMPLETED " + task_id
            if previous and (not retry or any(not (attempt / "finished.json").exists() for attempt in previous)):
                raise Gate("Explicit retry requires a finalized, unsuccessful attempt")
            if gpu and any(not (p / "finished.json").exists()
                           and read(p / "started.json")["device"] == "gpu" for p in attempts):
                raise Gate("GPU attempt still open, reconcile its ownership and elapsed allocation")
            if len(attempts) >= config["max_exploration_task_attempts"]:
                raise Gate("STOPPED: exploration task attempt budget")
            deadline = datetime.fromisoformat(config["exploration_deadline_utc"].replace("Z", "+00:00"))
            wall_left = (deadline - now()).total_seconds()
            if wall_left < reservation or (gpu and budget(config, attempts) < reservation):
                raise Gate("STOPPED: wall-clock or GPU-hour budget")
            attempt = root / "runs" / task_id / uuid.uuid4().hex
            attempt.mkdir(parents=True)
            write_new(attempt / "manifest.json", task)
            write_new(attempt / "approval.json", approval)
            started = {"task_id": task_id, "wall_seconds_reserved": reservation,
                       "device": task["device"], "time_utc": now().isoformat(),
                       "runner_pid": os.getpid()}
            if gpu:
                started["initial_gpu"] = gpu_first_check_after_lock
                if not (queue / "gpu-first-ready.json").exists():
                    write_new(queue / "gpu-first-ready.json", {"time_utc": now().isoformat()})
            write_new(attempt / "started.json", started)
        env = dict(os.environ, CUDA_VISIBLE_DEVICES=config["gpu_device_uuid"] if gpu else "",
                   ICML_RUN_DIR=str(attempt), ICML_TASK_SEED=str(task["seed"]),
                   PYTHONHASHSEED=str(task["seed"]))
        for signum in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
            signal.signal(signum, on_signal)
        start = time.monotonic()
        process = None
        status = "FAILED"
        detail = None
        try:
            if gpu:
                gpu_status(config)
            with (attempt / "stdout.log").open("xb") as out, (attempt / "stderr.log").open("xb") as err, \
                 (attempt / "resources.jsonl").open("x", buffering=1) as resources:
                process = sp.Popen(task["command"], cwd=root, env=env, stdout=out, stderr=err,
                                   start_new_session=True)
                write_new(attempt / "process.json", {"pid": process.pid, "group": process.pid})
                while process.poll() is None:
                    if time.monotonic() - start >= duration:
                        raise Gate("Wall time reached")
                    stats = sample(root, process.pid)
                    if gpu and stats.get("live_process_metrics") == "unavailable":
                        raise Gate("GPU execution requires live process resource monitoring")
                    if gpu:
                        stats["gpu"] = gpu_status(config, process.pid)
                    resources.write(json.dumps({"elapsed": time.monotonic() - start, **stats}) + "\n")
                    try:
                        process.wait(timeout=min(2, max(.05, duration - (time.monotonic() - start))))
                    except sp.TimeoutExpired:
                        pass
                detail = process.returncode
                if process.returncode == 0 and time.monotonic() - start < duration:
                    for rel in task["required_outputs"]:
                        checked_path(attempt, rel)
                    status = "COMPLETED"
        except (Gate, InterruptedError, OSError, ValueError, sp.SubprocessError) as exc:
            detail = str(exc)
        finally:
            if process is not None:
                stop_owned(process)
            usage = resource.getrusage(resource.RUSAGE_CHILDREN)
            write_new(attempt / "finished.json", {
                "child_rusage_cpu_seconds": usage.ru_utime + usage.ru_stime,
                "child_rusage_max_rss_native": usage.ru_maxrss,
                "child_rusage_rss_units": "bytes" if os.uname().sysname == "Darwin" else "KiB",
                "status": status, "detail": detail, "time_utc": now().isoformat(),
                "wall_seconds": time.monotonic() - start,
            })
        return f"{status} {attempt.relative_to(root)}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("operation", choices=("check-gpu", "run", "list"))
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--approval", type=Path)
    parser.add_argument("--retry", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()
    try:
        if args.operation == "check-gpu":
            print(json.dumps(gpu_status(read(root / "PROJECT_CONFIG"))))
        elif args.operation == "list":
            for attempt in attempts_for(root):
                final = attempt / "finished.json"
                print(attempt.relative_to(root), read(final)["status"] if final.exists() else "UNRESOLVED")
        else:
            if args.manifest is None or args.approval is None:
                parser.error("run requires --manifest and --approval")
            result = execute(root, args.manifest, args.approval, args.retry)
            print(result)
            return int(result.startswith("FAILED"))
    except (Gate, ValueError, KeyError, OSError, sp.SubprocessError) as exc:
        print(str(exc))
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
