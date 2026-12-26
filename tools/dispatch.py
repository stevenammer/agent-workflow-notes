#!/usr/bin/env python3
"""Small, local dispatcher for queued Codex jobs."""
import argparse
import fcntl
import json
import os
import re
import shlex
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent
USAGE_LIMIT = ("usage limit", "rate limit", "too many requests", "quota exceeded")

# Keep this deliberately small and local.  It is a safety net for worker output,
# not a credential validator.
SECRET_VALUE = r"(?:\"(?:[^\"\\]|\\.)*\"?|'(?:[^'\\]|\\.)*'?|[^\s,;&}\]]+)"
# NAME=value, or NAME: value with optional quotes around the name (JSON, YAML, HTTP headers).
SENSITIVE_VALUE = re.compile(r"(?:\\(?=\"))?" + SECRET_VALUE)
ASSIGNMENT = re.compile(r"(?<![A-Za-z0-9_-])([A-Za-z0-9_-]{1,128})\\?[\"']?\s{0,8}[=:]\s{0,8}")
SENSITIVE_NAME = re.compile(  # "token" must end the name or stand alone in it, so max_tokens stays readable
    r"(?i)api[_-]?key|access[_-]?key|secret|password|passwd|passphrase|private[_-]?key|token$|(?:^|[_-])token[_-]"
    r"|(?:^|[_-])pwd$|credentials?$"
)
# Settings about a secret, not the secret: password_min_length, secret_name, eos_token.
HARMLESS_NAME = re.compile(r"(?i)[_-](?:name|length|policy|type|count|limit)$|^(?:bos|eos|pad|unk|sep|cls|mask)_token$")


def _hide_assignments(text):
    """Hide a value only after a sensitive name. Other names use up nothing, so "log: token=x" is still seen."""
    out, kept = [], 0
    for match in ASSIGNMENT.finditer(text):
        name = match.group(1)
        if match.start() < kept or HARMLESS_NAME.search(name) or not SENSITIVE_NAME.search(name):
            continue
        value = SENSITIVE_VALUE.match(text, match.end())
        if value:
            out += [text[kept:match.end()], "[REDACTED]"]
            kept = value.end()
    return "".join(out) + text[kept:]


TOKEN_PATTERNS = (
    re.compile(r"\bsk-(?=[a-z_-]{0,40}[A-Z0-9]|[a-z]{16})[A-Za-z0-9_-]+"),  # not sk-learn
    re.compile(r"\b(?:[srp]k_(?:live|test)_|whsec_)[A-Za-z0-9]{8,}"),
    re.compile(r"\bgsk_[A-Za-z0-9_-]+"),
    re.compile(r"\bAIza[A-Za-z0-9_-]{10,}"),
    re.compile(r"\b(?:gh[pousr]_|github_pat_|glpat-|hf_|r8_|npm_)[A-Za-z0-9_-]{12,}"),
    re.compile(r"\bxox[a-z]-[A-Za-z0-9-]{8,}"),
    re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]*"),
    re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/-]{8,}=*"),
    re.compile(r"\b(?i:basic)\s+(?=[A-Za-z0-9+/]+[A-Z0-9=])[A-Za-z0-9+/]{8,}=*"),  # not "basic formatting"
)
COOKIE = re.compile(r"(?i)\b((?:set-)?cookie\s*:\s*)[^\r\n]+")
URL_PASSWORD = re.compile(r"(://[^\s/:@]*:)[^\s/@]+(@)")
# Places a secret sits with no NAME=value: each keeps group 1 and hides the rest.
IN_CONTEXT = (
    re.compile(r"(?i)(\bauthorization[\"']?\s{0,8}[:=]\s{0,8}[\"']?)(?:(?:token|apikey|key|digest|negotiate)\s+[^\s\"',]+|[^\s\"',]{16,})"),
    re.compile(r"(?i)((?:^|\s)--?(?:password|passwd|passphrase|pwd|token|secret|api-?key|access-token|auth-token|client-secret)\s+)(?!-)\S+"),
    re.compile(r"((?:^|\s)(?:-u|--user)\s+[\"']?(?!\d+:\d+\b)[^\s:\"']{1,128}:)[^\s\"']+"),
    re.compile(r"(://)(?=[^\s/:@]*\d)[^\s/:@]{12,}(?=@)"),
    re.compile(r"(?i)([?&](?:auth|key|sig|signature|x-(?:amz|goog)-(?:signature|credential))=)[^\s&#\"']+"),
    re.compile(r"(?i)(\b(?:password|passphrase|api key|secret|token)\s+(?:is|was)\s+)(?=\S*\d)\S{6,}"),
)
PRIVATE_KEY_BEGIN = re.compile(r"-----BEGIN(?: [A-Z0-9]+)* PRIVATE KEY-----")
PRIVATE_KEY_END = re.compile(r"-----END(?: [A-Z0-9]+)* PRIVATE KEY-----")


class Redactor:
    """Redact a stream one line at a time before it is persisted or printed."""

    def __init__(self):
        self.in_private_key = False

    def redact(self, text):
        out = ""
        while True:  # a key block may start and end anywhere in a line
            if self.in_private_key:
                end = PRIVATE_KEY_END.search(text)
                if not end:
                    return out
                self.in_private_key = False
                text = text[end.end():]
            begin = PRIVATE_KEY_BEGIN.search(text)
            if not begin:
                return out + self._redact_plain(text)
            out += self._redact_plain(text[:begin.start()]) + "[REDACTED PRIVATE KEY]"
            self.in_private_key = True
            text = text[begin.end():]

    @staticmethod
    def _redact_plain(text):
        # Whole keys go first, so "Authorization: Bearer x" can't lose only its first word.
        for pattern in TOKEN_PATTERNS:
            text = pattern.sub("[REDACTED]", text)
        text = COOKIE.sub(r"\1[REDACTED]", text)
        text = URL_PASSWORD.sub(r"\1[REDACTED]\2", text)
        for pattern in IN_CONTEXT:
            text = pattern.sub(r"\1[REDACTED]", text)
        return _hide_assignments(text)


def redact_text(text):
    """Redact text intended for console output, including multi-line key blocks."""
    redactor = Redactor()
    return "".join(redactor.redact(line) for line in text.splitlines(keepends=True))


def redact_run(log_path, command, receipt=None, popen=subprocess.Popen):
    """Run a child and write only redacted combined output to *log_path*."""
    Path(log_path).parent.mkdir(parents=True, exist_ok=True)
    redactor = Redactor()
    with Path(log_path).open("w", encoding="utf-8") as log:
        child = popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                      text=True, errors="replace")
        assert child.stdout is not None
        with child.stdout:
            for line in child.stdout:
                log.write(redactor.redact(line))
                log.flush()
        rc = child.wait()
    if receipt:
        Path(receipt).write_text(json.dumps({"exit_code": rc}) + "\n")
    return rc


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
    log = ROOT / ".dispatch" / (job["id"] + ".log")
    worker = [os.environ.get("WORKER_CODEX", "codex"), "exec", "-s", "workspace-write",
              "-m", model_for(job), "-C", worktree, prompt_for(job, queue_dir)]
    cmd = [os.environ.get("WORKER_SETSID", "setsid"), "-f", sys.executable, str(Path(__file__).resolve()),
           "--redact-run", str(log), "--receipt", str(complete), "--"] + worker
    if dry_run:
        print("WOULD LAUNCH " + redact_text(shlex.join(cmd)))
        return
    complete.parent.mkdir(exist_ok=True)   # only a real launch touches the disk
    complete.unlink(missing_ok=True)
    popen(cmd, start_new_session=False)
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
        now = time.time()
        for job in all_jobs:
            if (job.get("lane") == "codex" and job.get("status") == "backoff"
                    and job.get("retry_after", 0) <= now):
                job["status"] = "ready"
        for job in all_jobs:
            if job.get("lane") == "codex" and job.get("status") == "running":
                finish(job, dry_run=dry_run)
        active = sum(j.get("lane") == "codex" and j.get("status") == "running" for j in all_jobs)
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


def watch(queue, limit, seconds, dry_run=False, sleep=time.sleep):
    """Keep ticking while codex work is active, waiting through usage backoff."""
    while True:
        tick(queue, limit, dry_run=dry_run)
        with locked_queue(queue, write=False) as data:
            relevant = [job for job in jobs(data) if job.get("lane") == "codex"]
            active = [job for job in relevant if job.get("status") in ("ready", "running")]
            waiting = [job for job in relevant if job.get("status") == "backoff"]
        if not active and not waiting:
            return
        if waiting and not active:
            delay = max(0, min(job.get("retry_after", time.time()) for job in waiting) - time.time())
            sleep(max(seconds, delay))
        else:
            sleep(seconds)


def main(argv=None):
    # This private entry point is used by the detached child.  It must be
    # handled before normal argument parsing so the child command remains opaque.
    raw = sys.argv[1:] if argv is None else argv
    if raw and raw[0] == "--redact-run":
        if len(raw) < 6 or raw[2] != "--receipt" or raw[4] != "--":
            raise SystemExit("invalid redaction wrapper arguments")
        return redact_run(raw[1], raw[5:], receipt=raw[3])
    parser = argparse.ArgumentParser()
    parser.add_argument("--queue", default="queue.json")
    parser.add_argument("--limit", type=int, default=int(os.environ.get("DISPATCH_LIMIT", "1")))
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--watch", type=float, metavar="SECONDS",
                        help="repeat ticks until codex jobs finish (or retry after backoff)")
    args = parser.parse_args(argv)
    if args.limit < 1:
        parser.error("--limit must be at least one")
    if args.watch is not None and args.watch <= 0:
        parser.error("--watch must be greater than zero")
    if args.watch is not None and args.dry_run:
        parser.error("--watch can't be used with --dry-run")
    queue = Path(args.queue)
    if not queue.is_file():
        parser.error("queue does not exist: %s" % queue)
    if args.watch is None:
        tick(queue, args.limit, args.dry_run)
    else:
        watch(queue, args.limit, args.watch)


if __name__ == "__main__":
    main()
