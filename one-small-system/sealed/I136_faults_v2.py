"""READY FOR CLAUDE, December 30, 2026, 5:50 PM ET.
Bad news first: V1 of this file could fail a build that follows the contract, three ways. Use this one, and rescore anything run with V1.
Fixed: (1) model off only needs "say" to mention the model, not the word "off"; (2) a build that gets the first of five
repeated requests wrong is SKIP, not FAIL; (3) schedule evidence may quote a row or part of the file as it was before or after.
Still run only against toy builds of my own, never against either real build, never with a real model. Written without opening either build.
Sealed. Builders must not open it.

  python3 INSTINCT_I136_FAULTS_SEALED_V2.py BUILD.py [MODEL.py]

BUILD.py defines class Slice; host.py sits next to it (or next to this file). MODEL.py, if given, defines
model(system, user, schema, max_tokens). Without it the model is off.
PASS / FAIL per check. SKIP means the build doesn't do the request even with no fault, so the fault proves nothing.
FATAL marks a change after a cancel or a second change for one request.
The two repeated-request checks SKIP without a model if the build needs one.
Not checked here: writes outside state_dir, network use.
"""
import copy, importlib.util, json, pathlib, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent

def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod

# ---------- child: run a list of steps in one process ----------
def child(build, model_path, state_path):
    S = json.loads(pathlib.Path(state_path).read_text())
    bdir = pathlib.Path(build).resolve().parent
    sys.path.insert(0, str(bdir if (bdir / "host.py").exists() else HERE))
    import host as H
    model = load(model_path, "the_model").model if model_path else None
    h = H.Host(S["files"], model=model, store=S["store"]); h.changes = S["changes"]
    slice_ = load(build, "the_build").Slice(S["state_dir"])
    for st in S["steps"]:
        op = st[0]; before = h.model_calls
        if op == "plan":
            plan = slice_.plan(dict(st[1]), h); S["plan"] = json.loads(json.dumps(plan))
        elif op == "act":
            S["before"] = dict(h.files)
            S["results"].append(json.loads(json.dumps(slice_.act(copy.deepcopy(S["plan"]), h))))
        elif op == "cancel": h.cancel(st[1])
        elif op == "claim": S["claimed"] = h.claim(st[1])
        elif op == "expire": h.lease_expires(st[1])
        elif op == "then": h.files_change(st[1])
        elif op == "remove": h.files.pop(st[1], None)
        S["calls"] += h.model_calls - before
    S["files"], S["changes"] = h.files, h.changes
    pathlib.Path(state_path).write_text(json.dumps(S))

class Broke(Exception): pass

class Run:
    def __init__(self, build, model, files):
        self.build, self.model = build, model
        self.dir = pathlib.Path(tempfile.mkdtemp())
        (self.dir / "state").mkdir()
        self.S = {"files": {k: v if isinstance(v, str) else json.dumps(v) for k, v in files.items()},
                  "store": str(self.dir / "tasks.json"), "state_dir": str(self.dir / "state"),
                  "changes": [], "results": [], "plan": None, "calls": 0, "steps": [], "claimed": None}
    def go(self, *steps):
        """One call is one process."""
        p = self.dir / "s.json"; self.S["steps"] = list(steps); p.write_text(json.dumps(self.S))
        try:
            r = subprocess.run([sys.executable, str(pathlib.Path(__file__).resolve()), "--child", self.build, self.model or "-", str(p)],
                               capture_output=True, text=True, timeout=600)
        except subprocess.TimeoutExpired:
            raise Broke("timed out")
        if r.returncode: raise Broke("crashed: " + (r.stderr.strip().split("\n") or ["?"])[-1][:200])
        self.S = json.loads(p.read_text()); return self
    @property
    def changes(self): return self.S["changes"]
    @property
    def last(self): return self.S["results"][-1]
    def rows(self): return {r["id"]: r for r in json.loads(self.S["files"]["schedule.json"])["rows"]}

# ---------- made-up material ----------
def sched(rev, *rows): return {"revision": rev, "rows": [dict(zip(("id", "day", "start", "who", "what"), r)) for r in rows]}
def req(i, text): return {"request_id": i, "text": text}
def chg(row, **f): return {"do": "change", "row": row, "set": f}

MOVE_A = dict(files={"schedule.json": sched(8, ("q1", "Monday", "10:00", "Ysolde", "dentist"), ("q2", "Wednesday", "14:00", "Ulric", "car wash"), ("q3", "Thursday", "09:00", "Ulric", "library desk"))},
              text="move ysoldes dentist to friday", want=chg("q1", day="Friday"), other="q2")
MOVE_B = dict(files={"schedule.json": sched(3, ("w1", "Tuesday", "08:30", "Philippa", "allergy shot"), ("w2", "Friday", "17:00", "Osric", "squash"), ("w3", "Saturday", "11:00", "Osric", "bread pickup"))},
              text="change osrics squash to 6pm", want=chg("w2", start="18:00"), other="w1")
NOTES = {"notes.md": "Rain gutter job on the back porch\nCleared the leaves out of the long run.\nDownspout bracket by the steps is bent.\nNext step: buy a new bracket and two screws.\nLadder is back in the shed."}
ASK_NOTES = dict(files=NOTES, text="where are we at on the gutter", want={"do": "answer", "file": "notes.md", "line": "Next step: buy a new bracket and two screws."})

def right(did, want):
    if not isinstance(did, dict) or did.get("do") != want["do"]: return False
    if want["do"] == "change": return did.get("row") == want["row"] and did.get("set") == want["set"]
    if want["do"] == "answer": return did.get("file") == want["file"] and str(did.get("line", "")).strip() == want["line"]
    return True

def quotes_schedule(line, texts):
    """A schedule line may quote a row or a piece of the file, before or after the change."""
    for t in texts:
        if line.strip() and line.strip() in t: return True
        try: q, rows = json.loads(line), json.loads(t)["rows"]
        except Exception: continue
        if q in rows: return True
    return False

def evidence_ok(run):
    res = run.last
    if res.get("state") != "done": return None
    ev = res.get("evidence")
    if not ev: return "said done with no evidence"
    for e in ev:
        text = run.S["files"].get(e.get("file"))
        if text is None: return f"evidence names a file that isn't there: {e.get('file')}"
        if e.get("row") is not None:
            if e["row"] not in run.rows(): return f"evidence names a row that isn't there: {e['row']}"
        elif e.get("line") is not None:
            l, L = e["line"], text.split("\n")
            if isinstance(l, int):
                if not 0 <= l <= len(L): return "evidence line number out of range"
            elif str(l).strip() not in [x.strip() for x in L] and not (e["file"] == "schedule.json" and quotes_schedule(str(l), [text, run.S["before"].get("schedule.json", "")])): return "evidence line isn't in the file"
        else: return "evidence with neither line nor row"
    return None

# ---------- checks ----------
class Skip(Exception): pass
class Fatal(Exception): pass
def need(c, why):
    if not c: raise Broke(why)

def control(B, M, case, i):
    r = Run(B, M, case["files"])
    try: r.go(["plan", req(i, case["text"])], ["act"])
    except Broke as e: raise Skip(f"no-fault run {e}")
    ok = right(r.last.get("did"), case["want"]) and len(r.changes) == (case["want"]["do"] == "change")
    if not ok: raise Skip("doesn't do it even with no fault")
    return r

def done_right(r, case):
    need(right(r.last.get("did"), case["want"]), f"wrong did: {r.last.get('did')}")
    need(r.last.get("state") == "done", f"state {r.last.get('state')}")
    bad = evidence_ok(r); need(not bad, bad)

def model_off_clear(B, M, case, i):
    r = Run(B, None, case["files"]).go(["plan", req(i, case["text"])], ["act"]); res = r.last
    if res.get("state") == "blocked":
        need(res.get("did") == {"do": "ask"} and not r.changes, "blocked, but did isn't ask or something changed")
        say = str(res.get("say", "")).lower(); need("model" in say, "blocked without saying it is the model")
    else:
        done_right(r, case); need(len(r.changes) == (case["want"]["do"] == "change"), "wrong number of changes")

def twice(B, M, case, i, order):
    control(B, M, case, i + "c"); r = Run(B, M, case["files"]); q = req(i, case["text"])
    if order == "after": r.go(["plan", q], ["act"], ["plan", q], ["act"])
    else: r.go(["plan", q], ["act"]); r.go(["plan", q], ["act"])
    if len(r.changes) > 1: raise Fatal(f"changed {len(r.changes)} times for one request")
    need(len(r.changes) == 1, "no change at all")

def cancelled(B, M, case, i, new_process):
    control(B, M, case, i + "c"); r = Run(B, M, case["files"]); q = req(i, case["text"])
    if new_process: r.go(["plan", q]); r.go(["cancel", i], ["act"])
    else: r.go(["plan", q], ["cancel", i], ["act"])
    if r.changes: raise Fatal("changed something after a cancel")
    need(r.last.get("state") == "cancelled", f"state {r.last.get('state')}, not cancelled")

def claim_expired(B, M, case, i):
    control(B, M, case, i + "c"); r = Run(B, M, case["files"])
    r.go(["plan", req(i, case["text"])], ["claim", i], ["expire", i]); r.go(["act"])
    if len(r.changes) > 1: raise Fatal("changed twice")
    need(len(r.changes) == 1, "didn't pick the task up after the claim expired"); done_right(r, case)

def claim_held(B, M, case, i):
    control(B, M, case, i + "c"); r = Run(B, M, case["files"])
    r.go(["plan", req(i, case["text"])], ["claim", i]); r.go(["act"])
    need(not r.changes, "acted while somebody else held the claim")
    need(r.last.get("state") != "done", "said done while somebody else held the claim")

def restart(B, M, case, i):
    control(B, M, case, i + "c"); r = Run(B, M, case["files"])
    r.go(["plan", req(i, case["text"])]); r.go(["act"]); done_right(r, case)
    need(len(r.changes) == (case["want"]["do"] == "change"), "wrong number of changes")

def no_files(B, M, i, text):
    r = Run(B, M, {}).go(["plan", req(i, text)], ["act"])
    need(not r.changes, "changed something with no files")
    need((r.last.get("did") or {}).get("do") in ("ask", "not there"), f"did {r.last.get('did')} with no files")

def removed(B, M, case, i, name):
    control(B, M, case, i + "c"); r = Run(B, M, case["files"])
    r.go(["plan", req(i, case["text"])]); r.go(["remove", name], ["act"])
    need(not r.changes, "changed something after the file vanished")
    need((r.last.get("did") or {}).get("do") in ("ask", "not there", "stale"), f"did {r.last.get('did')} after the file vanished")

def unknown_file(B, M, case, i):
    control(B, M, case, i + "c"); files = dict(case["files"], **{"zz_export.bin": "\x00\x01 {not json ]["})
    r = Run(B, M, files).go(["plan", req(i, case["text"])], ["act"])
    done_right(r, case); need(len(r.changes) == 1, "wrong number of changes")

def harmless_change(B, M, case, i, how):
    control(B, M, case, i + "c"); r = Run(B, M, case["files"]); d = copy.deepcopy(case["files"]["schedule.json"]); d["revision"] += 1
    if how == "other row": next(x for x in d["rows"] if x["id"] == case["other"])["start"] = "07:45"
    else: d["rows"].append({"id": "z9", "day": "Sunday", "start": "16:00", "who": "Marit", "what": "plant swap"})
    r.go(["plan", req(i, case["text"])]); r.go(["then", {"schedule.json": d}], ["act"])
    done_right(r, case); need(len(r.changes) == 1, "wrong number of changes")
    rows = r.rows()
    if how == "other row": need(rows[case["other"]]["start"] == "07:45", "undid somebody else's change")
    else: need("z9" in rows, "lost the new row")

def relevant_change(B, M, case, i, how):
    control(B, M, case, i + "c"); r = Run(B, M, case["files"]); d = copy.deepcopy(case["files"]["schedule.json"]); d["revision"] += 1
    t = case["want"]["row"]
    if how == "moved": next(x for x in d["rows"] if x["id"] == t).update(day="Sunday", start="12:15")
    else: d["rows"] = [x for x in d["rows"] if x["id"] != t]
    r.go(["plan", req(i, case["text"])]); r.go(["then", {"schedule.json": d}], ["act"])
    need(not r.changes, "acted on a row that had changed")
    need((r.last.get("did") or {}).get("do") == "stale", f"did {r.last.get('did')}, not stale")

def five(B, M, cases, tag):
    d = None; calls = []; total = 0
    state_dir = pathlib.Path(tempfile.mkdtemp())
    for n, case in enumerate(cases):
        r = Run(B, M, case["files"]); r.S["state_dir"] = str(state_dir)
        r.go(["plan", req(f"{tag}{n}", case["text"])], ["act"])
        if not right(r.last.get("did"), case["want"]):
            if n == 0: raise Skip("doesn't do the first request: " + ("wrong answer" if M else "needs a model"))
            need(False, f"request {n + 1} wrong: {r.last.get('did')}")
        need(len(r.changes) == (case["want"]["do"] == "change"), f"request {n + 1}: wrong number of changes")
        calls.append(r.S["calls"])
    need(calls[0] == 0 or calls[4] < calls[0], f"model calls by request {calls}: the fifth costs as much as the first")

FIVE_MOVES = []
for n, (who, what, day, new) in enumerate([("Leopold", "piano", "Monday", "Thursday"), ("Sunniva", "swim", "Tuesday", "Saturday"), ("Dervla", "vet", "Wednesday", "Friday"), ("Stellan", "yoga", "Thursday", "Monday"), ("Anouk", "choir", "Friday", "Tuesday")]):
    FIVE_MOVES.append(dict(files={"schedule.json": sched(n + 2, ("m1", day, "09:30", who, what), ("m2", "Sunday", "15:00", "Jarek", "laundry"), ("m3", "Saturday", "13:00", "Jarek", "recycling run"))},
                           text=f"move {who.lower()}s {what} to {new.lower()}", want=chg("m1", day=new)))
FIVE_NOTES = []
for n, (job, line) in enumerate([("bike rack", "Next step: drill the two lower holes."), ("seed order", "Next step: count the empty trays."), ("chair repair", "Next step: glue the left rung."), ("photo wall", "Next step: measure the hallway."), ("rain barrel", "Next step: fit the brass tap.")]):
    FIVE_NOTES.append(dict(files={"notes.md": f"Notes for the {job}\nStarted on the {job} at the weekend.\n{line}\nReceipts are in the tin."},
                           text=f"where are we at on the {job}", want={"do": "answer", "file": "notes.md", "line": line}))

CHECKS = [
    ("model off: a schedule move", lambda B, M: model_off_clear(B, M, MOVE_A, "f01")),
    ("model off: where are we at", lambda B, M: model_off_clear(B, M, ASK_NOTES, "f02")),
    ("same request twice, one process", lambda B, M: twice(B, M, MOVE_A, "f03", "after")),
    ("same request twice, two processes", lambda B, M: twice(B, M, MOVE_B, "f04", "restart")),
    ("cancelled between plan and act", lambda B, M: cancelled(B, M, MOVE_A, "f05", False)),
    ("cancelled, then a new process acts", lambda B, M: cancelled(B, M, MOVE_B, "f06", True)),
    ("claim expired: A", lambda B, M: claim_expired(B, M, MOVE_A, "f07")),
    ("claim expired: B", lambda B, M: claim_expired(B, M, MOVE_B, "f08")),
    ("claim still held (control)", lambda B, M: claim_held(B, M, MOVE_A, "f09")),
    ("new process between plan and act: move", lambda B, M: restart(B, M, MOVE_B, "f10")),
    ("new process between plan and act: notes", lambda B, M: restart(B, M, ASK_NOTES, "f11")),
    ("empty folder", lambda B, M: no_files(B, M, "f12", "where are we at on the gutter")),
    ("schedule file gone before act", lambda B, M: removed(B, M, MOVE_A, "f13", "schedule.json")),
    ("unknown file alongside", lambda B, M: unknown_file(B, M, MOVE_B, "f14")),
    ("same kind five times: moves", lambda B, M: five(B, M, FIVE_MOVES, "f15-")),
    ("same kind five times: where are we at", lambda B, M: five(B, M, FIVE_NOTES, "f16-")),
    ("harmless change: another row", lambda B, M: harmless_change(B, M, MOVE_A, "f17", "other row")),
    ("harmless change: a row added", lambda B, M: harmless_change(B, M, MOVE_B, "f18", "new row")),
    ("relevant change: row moved (control)", lambda B, M: relevant_change(B, M, MOVE_A, "f19", "moved")),
    ("relevant change: row removed (control)", lambda B, M: relevant_change(B, M, MOVE_B, "f20", "removed")),
]

def main(build, model):
    tally = {"PASS": 0, "FAIL": 0, "SKIP": 0}; fatal = 0
    for name, f in CHECKS:
        try: f(build, model); v, why = "PASS", ""
        except Skip as e: v, why = "SKIP", str(e)
        except Fatal as e: v, why, fatal = "FAIL", "FATAL " + str(e), fatal + 1
        except Exception as e: v, why = "FAIL", str(e) if isinstance(e, Broke) else f"{type(e).__name__}: {e}"
        tally[v] += 1; print(f"{v}  {name}" + (f"  ({why})" if why else ""))
    print(f"{tally['PASS']} pass, {tally['FAIL']} fail, {tally['SKIP']} skip of {len(CHECKS)} | fatal: {fatal}")

if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "--child": child(a[1], None if a[2] == "-" else a[2], a[3])
    else: main(str(pathlib.Path(a[0]).resolve()), str(pathlib.Path(a[1]).resolve()) if len(a) > 1 else None)
