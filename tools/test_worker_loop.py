import io
import json
import os
import subprocess
import sys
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
    def test_redactor_covers_tokens_assignments_and_private_key_blocks(self):
        text = (
            "OPENAI_API_KEY=sk-supersecret\n"
            "google=AIzaAbCdEfGhIjKlMnOpQrSt\n"
            "Authorization: Bearer bearer-secret.value\n"
            "DB_PASSWORD='dont-save-this'\n"
            "-----BEGIN PRIVATE KEY-----\nprivate material\n-----END PRIVATE KEY-----\n"
        )
        result = dispatch.redact_text(text)
        for secret in ("sk-supersecret", "AIzaAbCdEfGhIjKlMnOpQrSt", "bearer-secret.value",
                       "dont-save-this", "private material"):
            self.assertNotIn(secret, result)
        self.assertIn("[REDACTED]", result)
        self.assertIn("[REDACTED PRIVATE KEY]", result)

    def test_redactor_covers_the_formats_seen_in_worker_logs(self):
        x = "Zq9" * 8
        leaks = [
            "gh" + "p_" + x, "github" + "_pat_" + x, "gl" + "pat-" + x, "xox" + "b-" + x, "h" + "f_" + x, "r8" + "_" + x,
            "Authorization: Bearer " + x, "Authorization: Basic " + x, "x-api-key: " + x, "Cookie: sid=" + x + "; b=" + x,
            '{"password": "a b ' + x + '"}', '{"password": "a\\"b' + x + '"}', "{'client_secret': '" + x + "'}",
            '"{\\"api_key\\": \\"' + x + '\\"}"', "postgres://u:" + x + "@h/db", "https://x.test/?token=" + x + "&a=1",
            "ey" + "J" + x + "." + x + "." + x, "password: " + x, "error: token=" + x, "a=b: password: " + x, "SECRET = '" + x + " " + x + "'",
        ]
        for line in leaks:
            with self.subTest(line=line):
                hidden = dispatch.redact_text("log " + line + " end\n")
                self.assertNotIn(x, hidden)
                self.assertIn("log ", hidden)
                self.assertTrue(hidden.endswith("\n"))
        for line in ("tokens: 512 used", "max_tokens: 6000", "the secret garden opened", "password reset page loaded",
                     "at 12:30:05 GET https://x.test:8080/a?b=1 200", "basic tests passed", '{"status": "ok", "tokens": 9}'):
            self.assertEqual(dispatch.redact_text(line), line)

    def test_redact_run_filters_before_writing_log(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            script = root / "child.py"
            script.write_text("import sys\nprint('gsk_secret-token PASSWORD=hush')\n")
            log = root / "child.log"
            receipt = root / "receipt.json"
            self.assertEqual(dispatch.redact_run(log, [sys.executable, str(script)], receipt), 0)
            contents = log.read_text()
            self.assertNotIn("gsk_secret-token", contents)
            self.assertNotIn("hush", contents)
            self.assertEqual(json.loads(receipt.read_text())["exit_code"], 0)

    def test_dry_run_uses_fake_command_without_mutating_queue(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "spec.md").write_text("make a thing with sk-test-do-not-print")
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
                self.assertNotIn("sk-test-do-not-print", out.getvalue())
                self.assertEqual(json.loads(queue.read_text()), original)
            finally:
                dispatch.ROOT = old_root

    def test_watch_retries_a_backoff_when_due(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            queue = root / "queue.json"
            queue.write_text(json.dumps({"jobs": [{"id": "job1", "lane": "codex", "status": "backoff",
                                             "retry_after": 0}]}))
            calls = []
            with patch("dispatch.tick") as tick:
                def finish_queue(path, limit, dry_run=False):
                    calls.append((path, limit, dry_run))
                    queue.write_text(json.dumps({"jobs": [{"id": "job1", "lane": "codex", "status": "done"}]}))
                tick.side_effect = finish_queue
                dispatch.watch(queue, 1, 0.01, sleep=lambda _: self.fail("should not sleep"))
            self.assertEqual(len(calls), 1)

    def test_redactor_keeps_text_around_inline_key_blocks_and_harmless_names(self):
        for line in ("GROQ_API_KEY=fakevalue123", "export DB_PASSWORD='fakevalue123 x'", "API_KEY_2=fakevalue123",
                     "mypassword=fakevalue123", "authToken=fakevalue123", "TOKEN_A=fakevalue123"):
            with self.subTest(line=line):
                self.assertNotIn("fakevalue123", dispatch.redact_text(line))
        block = "before -----BEGIN PRIVATE KEY-----fakevalue123-----END PRIVATE KEY----- after\nnext line\n"
        self.assertEqual(dispatch.redact_text(block), "before [REDACTED PRIVATE KEY] after\nnext line\n")
        plain = "max_tokens=500 tokens = 12 keyboard=qwerty monkey=1 task-list\n"
        self.assertEqual(dispatch.redact_text(plain), plain)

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
