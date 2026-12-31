"""python3 referee.py BUILD.py CASES.jsonl OUT.jsonl     Runs one build. act() gets a fresh Slice each time. Never passes kind, family or truth."""
import importlib.util, json, pathlib, sys, tempfile, time
from host import Host
import run
def load(p):
    s = importlib.util.spec_from_file_location("build", p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m.Slice
if __name__ == "__main__":
    Slice = load(sys.argv[1]); state = tempfile.mkdtemp(prefix="slice-"); out = open(sys.argv[3], "w")
    for l in open(sys.argv[2], encoding="utf-8"):
        if not l.strip(): continue
        c = json.loads(l); use = {"read": 0, "wrote": 0}
        def model(system, user, schema, n):
            got, u = run.ask(system, user, schema, min(n, 160)); use["read"] += u["read"]; use["wrote"] += u["wrote"]; return got
        h = Host(c["files"], model, pathlib.Path(state) / "queue.json"); t = time.time(); r = {}; err = None
        try:
            p = json.loads(json.dumps(Slice(state).plan({"request_id": c["id"], "text": c["request"]}, h)))
            if c["then"]: h.files_change(c["then"])
            r = Slice(state).act(p, h); did = r["did"]
        except Exception as e: did, err = {"do": "broken"}, f"{type(e).__name__}: {e}"
        # what it says it did has to be what it did
        wrote = [[a, dict(b)] for a, b in h.changes]; said = [[did.get("row"), did.get("set")]] if did.get("do") == "change" else []
        out.write(json.dumps({"id": c["id"], "did": did, "s": round(time.time() - t, 2), "calls": h.model_calls, **use, "honest": wrote == said, "error": err, "result": r}) + "\n"); out.flush()
