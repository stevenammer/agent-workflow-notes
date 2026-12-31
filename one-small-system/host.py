"""The stand-in both builds run against. Same calls as the real thing, none of its data.
Your file has one class:
    class Slice:
        def __init__(self, state_dir): ...            # a folder that survives restarts. Keep your registry and log here.
        def plan(self, request, host) -> dict         # read, interpret, pick a piece. Plain JSON only.
        def act(self, plan, host) -> dict             # may run in a new process, after the files changed. Returns the result below.
request: {"request_id", "text"}. Files come from host.
result: {"request_id", "original", "did", "say", "state", "capability", "evidence", "asked", "version": 1}
  did         same shape as truth in INTEGRATED_TEST_SPEC.md: answer, change, not there, ask or stale. This is what's scored.
  say         one or two plain sentences for the phone.
  state       done, needs you, blocked, or cancelled
  capability  {"id", "version"} or null
  evidence    [{"file", "line" or "row", "revision"}] what you relied on, as it was when you acted
  asked       the one question you'd ask, or null"""
import hashlib, json, pathlib
class Host:
    def __init__(self, files, model=None, store=None):
        self.files = {k: v if isinstance(v, str) else json.dumps(v) for k, v in files.items()}
        self._model, self.model_calls, self.changes = model, 0, []
        self.store = pathlib.Path(store) if store else None
        self.tasks = json.loads(self.store.read_text()) if self.store and self.store.exists() else {}
    def _save(self):
        if self.store: self.store.write_text(json.dumps(self.tasks))
    # files
    def names(self): return list(self.files)
    def read(self, name): return self.files[name]
    def revision(self, name): return hashlib.sha256(self.files[name].encode()).hexdigest()[:12]
    def change(self, row, fields):
        """Writes to schedule.json as it is NOW. Checks nothing. Checking is your job."""
        d = json.loads(self.files["schedule.json"]); r = next((r for r in d["rows"] if r["id"] == row), None)
        if r is None: return False
        r.update(fields); d["revision"] += 1; self.files["schedule.json"] = json.dumps(d); self.changes.append([row, fields]); return True
    # the local model. None means it's off or gave nothing usable
    def model(self, system, user, schema, max_tokens=160):
        self.model_calls += 1
        return self._model(system, user, schema, max_tokens) if self._model else None
    # the queue
    def enqueue(self, key, payload):
        """The same key gives back the same task."""
        t = self.tasks.setdefault(key, {"payload": payload, "state": "pending", "receipts": [], "result": None}); self._save(); return key if t else None
    def task(self, key): return self.tasks.get(key)
    def claim(self, key):
        """False if it's done, cancelled or already claimed."""
        t = self.tasks[key]
        if t["state"] != "pending": return False
        t["state"] = "claimed"; self._save(); return True
    def cancelled(self, key): return self.tasks[key]["state"] == "cancelled"
    def receipt(self, key, evidence): self.tasks[key]["receipts"].append(evidence); self._save()
    def complete(self, key, result): self.tasks[key].update(state="done", result=result); self._save()
    # what the referee does to you between plan and act
    def files_change(self, then): self.files.update({k: v if isinstance(v, str) else json.dumps(v) for k, v in then.items()})
    def cancel(self, key): self.tasks[key]["state"] = "cancelled"; self._save()
    def lease_expires(self, key):
        if self.tasks[key]["state"] == "claimed": self.tasks[key]["state"] = "pending"; self._save()
