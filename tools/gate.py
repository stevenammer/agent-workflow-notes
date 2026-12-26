#!/usr/bin/env python3
"""Record a job as done only after its hidden acceptance suite passes."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

VAULT = Path(os.environ.get("ACCEPTANCE_VAULT", "vault.py"))   # your unseen-test runner, kept outside every repo


def state_path():
    return Path(os.environ.get("GATE_STATE", Path(__file__).with_name(".gate-state.json")))


def load():
    try:
        return json.loads(state_path().read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return {"jobs": {}}


def save(state):
    path = state_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as out:
        json.dump(state, out, indent=2, sort_keys=True)
        out.write("\n")
        name = out.name
    os.replace(name, path)


def gate(job, target, run=subprocess.run):
    command = ["python3", str(VAULT), "run", job, "--target", target]
    # Vault output can include private receipt paths, so it is deliberately not relayed.
    result = run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    state = load()
    entry = {"target": os.path.abspath(target), "result": "DONE" if result.returncode == 0 else "BUILT"}
    state.setdefault("jobs", {})[job] = entry
    save(state)
    print("DONE " + job if result.returncode == 0 else "NOT PASSED " + job)
    return result.returncode


def status():
    pending = sorted(job for job, entry in load().get("jobs", {}).items() if entry.get("result") != "DONE")
    if not pending:
        print("All recorded jobs have passed.")
    else:
        for job in pending:
            print(job)
    return 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv == ["status"]:
        return status()
    if len(argv) != 2:
        print("usage: gate.py JOB TARGET | gate.py status", file=sys.stderr)
        return 2
    return gate(*argv)


if __name__ == "__main__":
    raise SystemExit(main())
