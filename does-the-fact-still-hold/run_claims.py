"""python3 -I run_claims.py BUILD.py|R1|R2 CHANGES.jsonl OUT.jsonl [KEYS.jsonl]     One claim per change, checked in a fresh process state."""
import importlib.util, json, re, sys, tempfile, time
N = lambda s: re.sub(r"\s+", " ", s).strip()
class R1:   # any change to the file flags it
    def __init__(self, d): self.c = {}
    def add(self, i, text, file, line, files): self.c[i] = (file, files[file])
    def check(self, files): return [{"id": i, "state": "gone" if f not in files else "holds" if files[f] == t else "recheck"} for i, (f, t) in self.c.items()]
class R2:   # flags it only when the exact line is missing
    def __init__(self, d): self.c = {}
    def add(self, i, text, file, line, files): self.c[i] = line
    def check(self, files): return [{"id": i, "state": "holds" if any(N(l) == N(x) for t in files.values() for x in t.split("\n")) else "gone"} for i, l in self.c.items()]
if __name__ == "__main__":
    b, src, out = sys.argv[1:4]
    if b in ("R1", "R2"): K = globals()[b]
    else: s = importlib.util.spec_from_file_location("b", b); m = importlib.util.module_from_spec(s); sys.modules["b"] = m; s.loader.exec_module(m); K = m.Claims
    keys = {k["id"]: k for k in map(json.loads, open(sys.argv[4]))} if len(sys.argv) > 4 else {}
    with open(out, "w") as o:
        for l in open(src, encoding="utf-8"):
            if not l.strip(): continue
            c = json.loads(l); d = tempfile.mkdtemp(prefix="claims-"); t = time.time(); err = None; r = {}
            try:
                K(d).add(c["id"], c["claim"], c["file"], c["line"], c["files"]) if b not in ("R1", "R2") else None
                k = K(d)
                if b in ("R1", "R2"): k.add(c["id"], c["claim"], c["file"], c["line"], c["files"])
                r = next(x for x in k.check(c["after"]) if x["id"] == c["id"])
            except Exception as e: err = repr(e)[:200]
            o.write(json.dumps({"id": c["id"], "state": r.get("state", "broken"), "why": r.get("why"), "new": r.get("new"), "s": round(time.time() - t, 4), "error": err}) + "\n")
