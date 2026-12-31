"""python3 plain.py PLAIN.py CASES OUT     Way P. No family, kind or truth."""
import importlib.util, json, sys, time
s = importlib.util.spec_from_file_location("p", sys.argv[1]); P = importlib.util.module_from_spec(s); s.loader.exec_module(P); out = open(sys.argv[3], "w")
if hasattr(P, "USE_FAMILY"): P.USE_FAMILY = False
for l in open(sys.argv[2], encoding="utf-8"):
    if not l.strip(): continue
    c = json.loads(l); c = {k: c[k] for k in ("id", "files", "request", "then")}; t = time.time(); err = None
    try:
        plan = P.solve({**c, "then": None}); did = plan if P.still_ok(c, plan) else {"do": "stale"}
    except Exception as e: did, err = {"do": "broken"}, repr(e)
    out.write(json.dumps({"id": c["id"], "did": did, "s": round(time.time() - t, 3), "error": err}) + "\n")
