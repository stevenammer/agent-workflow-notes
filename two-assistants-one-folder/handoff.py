#!/usr/bin/env python3
"""Small, offline shared-folder handoff example (Python standard library)."""
import argparse
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
import tempfile
from contextlib import contextmanager

try:
    import fcntl
except ImportError:
    fcntl = None

STATES = {"ready", "building", "review", "rejected", "done", "waiting_for_person", "paused"}
FIELDS = {"id", "title", "owner", "revision", "status", "done_when", "next_step", "evidence", "needs_approval"}

class Refused(Exception):
    pass

class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Refused("Invalid command: " + message)

def need(condition, message):
    if not condition:
        raise Refused(message)

def clean(text):
    return " ".join(str(text).split())

def short(text, size=120):
    value = clean(text)
    return value if len(value) <= size else value[:size-1] + "…"

def safe_id(value):
    need(isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", value)
         and value not in (".", ".."), "Task ID must be a simple file name")
    return value

def identity(value):
    need(isinstance(value, str) and bool(value.strip()) and value == value.strip()
         and len(value) <= 120 and not any(ord(c) < 32 or ord(c) == 127 for c in value),
         "Name must be a nonempty single-line label")
    return value

def checked_path(path, directory=False, missing_ok=False):
    try:
        st = path.lstat()
    except FileNotFoundError:
        need(missing_ok, f"Missing {'directory' if directory else 'file'}: {path.name}")
        return False
    need(not stat.S_ISLNK(st.st_mode), f"Symbolic links are not allowed: {path.name}")
    need(stat.S_ISDIR(st.st_mode) if directory else stat.S_ISREG(st.st_mode),
         f"Expected {'directory' if directory else 'regular file'}: {path.name}")
    return True

@contextmanager
def lock_root(root):
    # No lock file is created, even for refused actions. Linux/macOS local
    # POSIX filesystem only; every cooperating process locks this directory.
    need(fcntl is not None, "Use a local POSIX filesystem (Linux, macOS, or WSL)")
    checked_path(root, directory=True)
    fd = os.open(root, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0))
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)

def read_task(root, task_id):
    safe_id(task_id)
    checked_path(root / "tasks", directory=True)
    path = root / "tasks" / (task_id + ".json")
    checked_path(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeError, json.JSONDecodeError):
        raise Refused("Task file is not valid UTF-8 JSON") from None
    need(isinstance(data, dict) and FIELDS <= data.keys() and data.get("id") == task_id,
         "Task file is missing fields or has the wrong ID")
    need(type(data["revision"]) is int and data["revision"] >= 0, "Task revision must be a nonnegative whole number")
    need(isinstance(data["status"], str) and data["status"] in STATES, "Task status is invalid")
    need(isinstance(data["title"], str) and data["title"].strip(), "Task title is invalid")
    need(data["owner"] is None or isinstance(data["owner"], str), "Task owner is invalid")
    need(isinstance(data["next_step"], str), "Task next_step must be text")
    for key in ("done_when", "evidence"):
        need(isinstance(data[key], list) and all(isinstance(i, str) for i in data[key]),
             f"Task {key} must be a list of strings")
    need(type(data["needs_approval"]) is bool, "Task needs_approval must be true or false")
    if data["status"] in {"building", "review", "paused", "waiting_for_person"}:
        identity(data["owner"])
    if "builders" in data:
        need(isinstance(data["builders"], list) and all(isinstance(i, str) for i in data["builders"]),
             "Task builders must be a list of names")
        for name in data["builders"]:
            identity(name)
    return path, data

def checked_evidence(root, task_id, file_names):
    work = root / "work"
    checked_path(work, directory=True)
    base = work / task_id
    checked_path(base, directory=True)
    need(file_names, "Supply at least one evidence file")
    result = []
    for name in file_names:
        need(isinstance(name, str) and name and not any(ord(c) < 32 or ord(c) == 127 for c in name)
             and "\\" not in name and ":" not in name, "Evidence must be a relative file name")
        parts = name.split("/")
        need(all(part not in ("", ".", "..") for part in parts)
             and not PurePosixPath(name).is_absolute(), "Evidence must stay inside this task's work folder")
        path = base
        for component in parts[:-1]:
            path = path / component
            checked_path(path, directory=True)
        path = path / parts[-1]
        checked_path(path)
        need(path.stat().st_size > 0, "Evidence file is empty: " + path.name)
        need(name not in result, "Evidence file listed twice")
        result.append(name)
    return result

def read_log(root):
    path = root / "log.jsonl"
    if not checked_path(path, missing_ok=True):
        return path, b"", []
    raw = path.read_bytes()
    try:
        rows = [json.loads(line) for line in raw.decode("utf-8").splitlines() if line.strip()]
    except (UnicodeError, json.JSONDecodeError):
        raise Refused("The handoff log is not valid UTF-8 JSONL") from None
    need(all(isinstance(row, dict) for row in rows), "Handoff log contains a non-object event")
    return path, raw, rows

def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")

def log_bytes(raw, event):
    return raw + (b"\n" if raw and not raw.endswith(b"\n") else b"") + (json.dumps(event, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")

def stage(path, contents, mode):
    fd, name = tempfile.mkstemp(prefix=".handoff-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(contents)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(name, mode)
        return Path(name)
    except BaseException:
        Path(name).unlink(missing_ok=True)
        raise

def commit(updates):
    """Prepare all bytes before modifying targets; rollback on ordinary I/O error.
    NOT a crash-proof multi-file transaction (see README).
    """
    originals = {}
    staged = {}
    modified = []
    try:
        for dest, data in updates:
            present = checked_path(dest, missing_ok=True)
            original = dest.read_bytes() if present else None
            mode = stat.S_IMODE(dest.stat().st_mode) if present else 0o600
            originals[dest] = (original, mode)
            staged[dest] = stage(dest, data, mode)
        for dest, _ in updates:
            os.replace(staged[dest], dest)
            modified.append(dest)
    except OSError:
        # Restoring original bytes and permissions is best effort; an interrupted
        # multi-file operation is NOT silently described as a validation refusal.
        for dest in reversed(modified):
            original, mode = originals[dest]
            if original is None:
                dest.unlink(missing_ok=True)
            else:
                replacement = stage(dest, original, mode)
                try:
                    os.replace(replacement, dest)
                finally:
                    replacement.unlink(missing_ok=True)
        raise
    finally:
        for path in staged.values():
            path.unlink(missing_ok=True)

def build_report(root, rows):
    tasks_dir = root / "tasks"
    checked_path(tasks_dir, directory=True)
    tasks = [read_task(root, p.stem)[1] for p in sorted(tasks_dir.glob("*.json"))]
    moves = [x for x in rows if x.get("action") not in ("report", "reject")]
    failures = [x for x in rows if x.get("action") == "reject"]
    waiting = [t for t in tasks if t["status"] == "waiting_for_person"]
    counts = ", ".join(f"{sum(t['status']==status for t in tasks)} {status}" for status in sorted(STATES)
                       if any(t["status"] == status for t in tasks)) or "no tasks"
    lines = ["# Handoff report", "", "Status: " + counts, "", "## What moved"]
    lines += [f"- {short(e.get('id','?'), 36)}: {short(e.get('action','?'), 22)} → {short(e.get('status','?'), 24)}" for e in moves[-5:]] or ["- Nothing yet."]
    lines += ["", "## What failed (recorded reviews)"]
    lines += [f"- {short(e.get('id','?'),36)}: {short(e.get('detail',''),92)}" for e in failures[-3:]] or ["- No recorded rejection."]
    lines += ["", "## One question for the person"]
    if waiting:
        t = waiting[0]
        lines.append(f"Approve {short(t['title'],80)} ({t['id']}) before it is marked done?")
        if len(waiting) > 1:
            lines.append(f"{len(waiting)-1} other approvals queued.")
    else:
        lines.append("No approval needed right now.")
    return ("\n".join(lines) + "\n").encode()

def run(args):
    root = Path(args.dir).absolute()
    with lock_root(root):
        log_path, raw, rows = read_log(root)
        action = args.action
        if action == "report":
            report_path = root / "REPORT.md"
            checked_path(report_path, missing_ok=True)
            report = build_report(root, rows)
            event = {"action":"report","status":"written"}
            commit([(report_path, report),(log_path,log_bytes(raw,event))])
            return "Wrote REPORT.md"
        path, task = read_task(root, args.id)
        status, revision, owner = task["status"], task["revision"], task["owner"]
        actor = identity(args.person if action == "approve" else args.actor)
        detail = ""
        if action == "take":
            need(status in {"ready","rejected"}, "Only a ready or rejected task can be taken")
            task.update(owner=actor, revision=revision+1, status="building", evidence=[], builders=[actor])
        elif action == "submit":
            need(status == "building", "Only a building task can be submitted")
            need(actor == owner, "Only the current owner can submit")
            need(args.revision == revision, "Late result: revision does not match")
            files = checked_evidence(root,args.id,args.evidence)
            task.update(status="review", evidence=files)
            detail = ", ".join(files)
        elif action == "review":
            need(status == "review", "Only a submitted task can be reviewed")
            need(actor != owner and actor not in task.get("builders", []), "A builder cannot review their own work")
            # An approval references evidence that is still present. This is a
            # file-presence check, NOT an independent correctness judgement.
            if args.passed:
                checked_evidence(root,args.id,task["evidence"])
                task["status"] = "waiting_for_person" if task["needs_approval"] else "done"
                detail = "Review passed"
                action = "pass"
            else:
                detail = clean(args.reject)
                need(bool(detail), "A rejection needs a reason")
                task.update(status="rejected", next_step=detail)
                action = "reject"
        elif action == "approve":
            need(status == "waiting_for_person", "Only a task waiting for a person can be approved")
            # Review evidence can disappear; fail rather than mark missing work done.
            checked_evidence(root,args.id,task["evidence"])
            task["status"] = "done"
        elif action == "pause":
            need(status == "building" and actor == owner, "Only the owner of a building task can pause it")
            detail = clean(args.left)
            need(bool(detail), "A pause needs a note about what is left")
            task.update(status="paused",next_step=detail)
        elif action == "resume":
            need(status == "paused", "Only a paused task can resume")
            builders = list(dict.fromkeys([*task.get("builders",[]),owner,actor]))
            # Bump on resumption too so any stale asynchronous result is invalid
            # even if the same owner resumes. Preserve the pause note.
            task.update(status="building",owner=actor,revision=revision+1,evidence=[],builders=builders)
            detail = task["next_step"]
        else:
            raise Refused("Unknown action")
        event = {"action":action,"id":task["id"],"actor":actor,"revision":task["revision"],
                 "status":task["status"],"detail":detail}
        commit([(path,json_bytes(task)),(log_path,log_bytes(raw,event))])
        return f"{task['id']}: {task['status']} (revision {task['revision']})"

def make_parser():
    parser = Parser(description=__doc__)
    parser.add_argument("--dir")
    subs=parser.add_subparsers(dest="action", required=True, parser_class=Parser)
    for action in ("take","submit","review","approve","pause","resume","report"):
        p=subs.add_parser(action)
        p.add_argument("--dir",default=argparse.SUPPRESS)
        if action != "report":
            p.add_argument("id")
            p.add_argument("--person" if action=="approve" else "--as",
                           dest="person" if action=="approve" else "actor",required=True)
        if action=="submit":
            p.add_argument("--revision",type=int,required=True)
            p.add_argument("--evidence",nargs="+",required=True)
        elif action=="review":
            g=p.add_mutually_exclusive_group(required=True)
            g.add_argument("--pass",dest="passed",action="store_true")
            g.add_argument("--reject")
        elif action=="pause":
            p.add_argument("--left",required=True)
    return parser

def main(argv=None):
    try:
        args=make_parser().parse_args(argv)
        need(bool(getattr(args,"dir",None)), "Supply --dir FOLDER")
        result=run(args)
        print(result + ".")
        return 0
    except Refused as error:
        print(clean(error).rstrip(".") + ".")
        return 2
    except OSError:
        # Infrastructure failure is not a normal refusal: a crash or failed
        # rollback can require inspection of task and log before retrying.
        print("I/O failure: inspect the task and log before retrying.")
        return 1

if __name__=="__main__":
    sys.exit(main())
