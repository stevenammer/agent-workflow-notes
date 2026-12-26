import io
import json
import os
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import gate
import preflight
import dispatch


class GateTests(unittest.TestCase):
    def test_only_zero_is_done(self):
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ, {"GATE_STATE": td + "/state.json"}):
            fake = lambda *a, **k: subprocess.CompletedProcess(a[0], 1, "", "")
            self.assertEqual(gate.gate("x", td, fake), 1)
            self.assertIn("x", gate.load()["jobs"])
            self.assertEqual(gate.load()["jobs"]["x"]["result"], "BUILT")
            ok = lambda *a, **k: subprocess.CompletedProcess(a[0], 0, "secret path", "")
            self.assertEqual(gate.gate("x", td, ok), 0)
            self.assertEqual(gate.load()["jobs"]["x"]["result"], "DONE")


class PreflightTests(unittest.TestCase):
    def test_fake_commands(self):
        def fake(cmd, **kwargs):
            out = "List\nserial\tdevice\n" if cmd[0] == "adb" else ""
            return subprocess.CompletedProcess(cmd, 0, out, "")
        with patch("preflight.health", return_value=True):
            output = io.StringIO()
            with redirect_stdout(output):
                self.assertTrue(preflight.check(fake, lambda _: type("D", (), {"free": 9 * 1024**3})(), True, lambda _: "/bin/x"))
        self.assertIn("adb device", output.getvalue())


class DispatchTests(unittest.TestCase):
    def test_dry_run_uses_fake_command_without_mutating_queue(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "spec.md").write_text("make a thing")
            queue = root / "queue.json"
            original = {"jobs": [{"id": "job1", "lane": "codex", "spec": "spec.md", "worktree": td, "status": "ready"}]}
            queue.write_text(json.dumps(original))
            old_root = dispatch.ROOT
            dispatch.ROOT = root
            try:
                out = io.StringIO()
                with redirect_stdout(out):
                    dispatch.tick(queue, 1, dry_run=True)
                self.assertIn("WOULD LAUNCH", out.getvalue())
                self.assertEqual(json.loads(queue.read_text()), original)
            finally:
                dispatch.ROOT = old_root

    def test_usage_limit_enters_backoff(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); old_root = dispatch.ROOT; dispatch.ROOT = root
            try:
                (root / ".dispatch").mkdir()
                job = {"id": "job1", "lane": "codex", "worktree": td, "status": "running"}
                dispatch.completion_path(job).write_text('{"exit_code": 1}')
                (root / ".dispatch" / "job1.log").write_text("Usage limit reached")
                dispatch.finish(job)
                self.assertEqual(job["status"], "backoff")
            finally:
                dispatch.ROOT = old_root


if __name__ == "__main__":
    unittest.main()
