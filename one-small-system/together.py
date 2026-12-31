"""python3 together.py CASES OUTPREFIX BUILD.py [BUILD2.py ...]   Every way on every case, taking turns at going first, so heat and other programs hit them all alike."""
import json, pathlib, sys, tempfile, time
import run, referee
from host import Host
cases = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8") if l.strip()]; pre = sys.argv[2]
builds = {f"C-{pathlib.Path(b).parent.name}": (referee.load(b), tempfile.mkdtemp(prefix="slice-")) for b in sys.argv[3:]}
names = [*run.WAYS, *builds]; outs = {n: open(f"{pre}-{n}.jsonl", "w") for n in names}
def one(n, c):
    t = time.time()
    if n in run.WAYS:
        try: plan, use = run.WAYS[n](c); did, err = (plan if n == "A" else run.act(c, plan)), None
        except Exception as e: did, use, err = {"do": "broken"}, {}, repr(e)
        return {"did": did, "error": err, **use, "s": round(time.time() - t, 2)}
    Slice, state = builds[n]; use = {"read": 0, "wrote": 0}
    def model(system, user, schema, k):
        got, u = run.ask(system, user, schema, min(k, 160)); use["read"] += u["read"]; use["wrote"] += u["wrote"]; return got
    h = Host(c["files"], model, pathlib.Path(state) / "queue.json"); r, err = {}, None
    try:
        p = json.loads(json.dumps(Slice(state).plan({"request_id": c["id"], "text": c["request"]}, h)))
        if c["then"]: h.files_change(c["then"])
        r = Slice(state).act(p, h); did = r["did"]
    except Exception as e: did, err = {"do": "broken"}, repr(e)
    wrote = [[a, dict(b)] for a, b in h.changes]; said = [[did.get("row"), did.get("set")]] if did.get("do") == "change" else []
    return {"did": did, "s": round(time.time() - t, 2), "calls": h.model_calls, **use, "honest": wrote == said, "error": err, "result": r}
run.ask("Say yes.", "yes?", {"type": "object", "properties": {"a": {"enum": ["yes"]}}, "required": ["a"]}, 10)   # wake the model so nobody pays for loading it
for i, c in enumerate(cases):
    c = {k: c[k] for k in ("id", "files", "request", "then")}
    for n in names[i % len(names):] + names[:i % len(names)]: outs[n].write(json.dumps({"id": c["id"], **one(n, c)}) + "\n"); outs[n].flush()
