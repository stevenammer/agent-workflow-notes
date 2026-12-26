#!/usr/bin/env python3
"""Small, local dispatcher for queued Codex jobs."""
import argparse
import fcntl
import json
import os
import shlex
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent
USAGE_LIMIT = ("usage limit", "rate limit", "too many requests", "quota exceeded")


@contextmanager
def locked_queue(path, write=True):
    lock = open(str(path) + ".lock", "a+")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX)
        data = json.loads(path.read_text())
        yield data
        if write:
            path.write_text(json.dumps(data, indent=2) + "\n")
    finally:
        fcntl.flock(lock, fcntl.LOCK_UN)
        lock.close()


def jobs(data):
    return data["jobs"] if isinstance(data, dict) else data


def completion_path(job):
    return ROOT / ".dispatch" / (job["id"] + ".json")


def model_for(job):
    return job.get("model") or os.environ.get("CODEX_MODEL", "gpt-5.6-terra")


def prompt_for(job, queue_dir=Path.cwd()):
    spec_path = Path(job["spec"])
    spec = (spec_path if spec_path.is_absolute() else queue_dir / spec_path).read_text()
    return "Implement this job specification. Do not push, deploy, install, or use paid APIs.\n\n" + spec


def launch(job, dry_run=False, popen=subprocess.Popen, queue_dir=Path.cwd()):
    worktree = os.path.abspath(job["worktree"])
    complete = completion_path(job)
    cmd = [os.environ.get("WORKER_SETSID", "setsid"), "-f", "sh", "-c",
           '"$0" exec -s workspace-write -m "$1" -C "$2" "$3"; rc=$?; '
           'printf \'{"exit_code":%s}\\n\' "$rc" > "$4"; exit "$rc"',
           os.environ.get("WORKER_CODEX", "codex"), model_for(job), worktree, prompt_for(job, queue_dir), str(complete)]
    if dry_run:
        print("WOULD LAUNCH " + shlex.join(cmd))
        return
    complete.parent.mkdir(exist_ok=True)   # only a real launch touches the disk
    complete.unlink(missing_ok=True)
    with (ROOT / ".dispatch" / (job["id"] + ".log")).open("ab") as log:
        popen(cmd, stdout=log, stderr=subprocess.STDOUT, start_new_session=False)
    job["status"] = "running"
    job["started_at"] = int(time.time())
    print("LAUNCHED " + job["id"])


def finish(job, dry_run=False, run=subprocess.run):
    receipt = completion_path(job)
    if not receipt.exists():
        return
    try:
        rc = json.loads(receipt.read_text())["exit_code"]
    except (ValueError, KeyError):
        return
    if dry_run:
        print("WOULD COMPLETE " + job["id"])
        return
    receipt.unlink()
    log = (ROOT / ".dispatch" / (job["id"] + ".log"))
    text = log.read_text(errors="replace").lower() if log.exists() else ""
    if any(marker in text for marker in USAGE_LIMIT):
        job["status"] = "backoff"
        job["retry_after"] = int(time.time()) + int(job.get("backoff_seconds", 3600))
        print("BACKOFF " + job["id"])
    elif rc:
        job["status"] = "build_failed"
        print("BUILD FAILED " + job["id"])
    else:
        if dry_run:
            print("WOULD GATE " + job["id"])
            return
        gate = run([sys.executable, str(ROOT / "gate.py"), job["id"], job["worktree"]],
                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        job["status"] = "done" if gate.returncode == 0 else "built"
        print("DONE " + job["id"] if gate.returncode == 0 else "BUILT, NOT PASSED " + job["id"])


def tick(queue, limit, dry_run=False):
    with locked_queue(queue, write=not dry_run) as data:
        all_jobs = jobs(data)
        for job in all_jobs:
            if job.get("lane") == "codex" and job.get("status") == "running":
                finish(job, dry_run=dry_run)
        active = sum(j.get("lane") == "codex" and j.get("status") == "running" for j in all_jobs)
        now = time.time()
        for job in all_jobs:
            if active >= limit:
                break
            if job.get("lane") != "codex" or job.get("status") != "ready":
                continue
            if job.get("retry_after", 0) > now:
                continue
            launch(job, dry_run=dry_run, queue_dir=queue.parent)
            if not dry_run:
                active += 1


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--queue", default="queue.json")
    parser.add_argument("--limit", type=int, default=int(os.environ.get("DISPATCH_LIMIT", "1")))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    if args.limit < 1:
        parser.error("--limit must be at least one")
    queue = Path(args.queue)
    if not queue.is_file():
        parser.error("queue does not exist: %s" % queue)
    tick(queue, args.limit, args.dry_run)


if __name__ == "__main__":
    main()
