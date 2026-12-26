#!/usr/bin/env python3
"""Read-only connection check for the worker setup."""
import os
import shutil
import subprocess
import http.client
from pathlib import Path


def command(cmd, run=subprocess.run):
    try:
        result = run(cmd, capture_output=True, text=True, timeout=5)
        return result.returncode == 0, result.stdout
    except (OSError, subprocess.TimeoutExpired):
        return False, ""


def health():
    try:
        connection = http.client.HTTPConnection("127.0.0.1", 4002, timeout=2)
        connection.request("GET", "/health")
        response = connection.getresponse()
        connection.close()
        return 200 <= response.status < 300
    except (OSError, http.client.HTTPException):
        return False


def check(run=subprocess.run, disk=shutil.disk_usage, plugged=None, which=shutil.which):
    adb_ok, adb = command(["adb", "devices"], run)
    device = adb_ok and any("\tdevice" in line for line in adb.splitlines())
    server = health()
    free = disk(".").free // (1024 * 1024 * 1024)
    if plugged is None:
        def online(path):
            try:
                return Path(path).read_text().strip() == "1"
            except OSError:
                return False
        plugged = any(online(str(p)) for p in Path("/sys/class/power_supply").glob("*/online"))   # the adapter is not always called AC
    gh_ok, _ = command(["gh", "auth", "status"], run)
    rows = [("adb device", device), ("malcolm-server :4002", server), ("disk free (%d GiB)" % free, free >= 5),
            ("power plugged", plugged), ("codex present", bool(which("codex"))), ("gh authenticated", gh_ok)]
    for name, ok in rows:
        print("%-24s %s" % (name, "OK" if ok else "MISSING"))
    return all(ok for _, ok in rows)


if __name__ == "__main__":
    raise SystemExit(0 if check() else 1)
