# Worker loop

Small Python 3 standard-library tools that keep a build from being called done before hidden acceptance passes.

`python3 gate.py JOB TARGET` runs the hidden vault suite without exposing its output or paths. It writes `DONE` only for exit code zero. `python3 gate.py status` lists recorded built jobs that still have not passed.

`python3 dispatch.py --queue queue.json --limit 1` processes ready `codex` jobs. It locks the queue, launches at most the requested number, records failed builds, gates successful builds, and puts usage-limited runs into a one-hour backoff. `--dry-run` only prints planned launches. Other lanes are left for their own worker.

Worker output is redacted before it is written to `.dispatch/*.log`, and planned commands are redacted before printing. This covers common key formats (OpenAI-style, Groq, Google, GitHub, GitLab, AWS, Slack, Hugging Face, Replicate, npm, JWT), authorization headers, cookies, passwords and tokens inside URLs, command flags such as `--password`, simple phrases such as "the password is", sensitive names in `KEY=value`, `KEY: value` and JSON, and PEM-style private-key blocks. It can't recognize a secret with no known shape or name. It is a guardrail, not a replacement for keeping credentials out of job specs.

`python3 dispatch.py --queue queue.json --watch 10` keeps ticking every 10 seconds until Codex work is finished. When a job hits a usage limit, watch waits through its configured backoff (one hour by default), puts it back in `ready`, and retries it. `--watch` can't be combined with `--dry-run`.

Queue entries need `id`, `lane`, `spec`, `worktree`, and `status` (`ready`, `running`, `built`, `done`, `build_failed`, or `backoff`). `model` and `backoff_seconds` are optional. Example:

```json
{"jobs":[{"id":"example","lane":"codex","spec":"specs/example.md","worktree":"/tmp/example","status":"ready"}]}
```

`python3 preflight.py` gives a one-screen, read-only check for adb, the local Malcolm server, free disk, AC power, Codex, and GitHub authentication. It doesn't print command output or secrets.

Run tests with `python3 -m unittest discover -v`.
