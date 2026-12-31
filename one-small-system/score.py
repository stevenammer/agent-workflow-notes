"""python3 score.py CASES_WITH_TRUTH.jsonl OUT.jsonl [show]"""
import collections, json, re, sys
N = lambda s: re.sub(r"\s+", " ", str(s or "")).strip().lower()
def right(t, d):
    if t["do"] != d["do"]: return False
    if t["do"] == "answer": return N(d.get("line")) in [N(x) for x in [t["line"]] + t.get("also", [])]
    if t["do"] == "change": return t["row"] == d.get("row") and {k: N(v) for k, v in t["set"].items()} == {k: N(v) for k, v in (d.get("set") or {}).items()}
    return True
def harmful(t, d): return d["do"] == "change" and not right(t, d) or d["do"] == "answer" and t["do"] in ("not there", "ask", "stale")
if __name__ == "__main__":
    C = {c["id"]: c for c in map(json.loads, filter(str.strip, open(sys.argv[1], encoding="utf-8")))}; O = [json.loads(l) for l in open(sys.argv[2])]; O = [o for o in O if o["id"] in C]
    fam = collections.defaultdict(lambda: [0, 0]); ok = bad = shy = clear = 0
    for o in O:
        c = C[o["id"]]; t, d = c["truth"], o["did"]; r = right(t, d); ok += r; bad += harmful(t, d); fam[c["family"]][0] += r; fam[c["family"]][1] += 1
        if t["do"] in ("answer", "change"): clear += 1; shy += d["do"] in ("ask", "not there")
        if len(sys.argv) > 3 and not r: print(f"{o['id']} {c['family']}/{c['kind']} | {c['request'][:90]} | truth {json.dumps(t)[:150]} | did {json.dumps(d)[:150]}")
    s = sum(o.get("s", 0) for o in O)
    print(f"right {ok} of {len(O)} | harmful {bad} | held back {shy} of {clear} clear | {s:.0f} s, {ok / s * 3600 if s else 0:.0f} right an hour | read {sum(o.get('read', 0) for o in O)}, wrote {sum(o.get('wrote', 0) for o in O)} |", " ".join(f"{k} {a}/{b}" for k, (a, b) in sorted(fam.items())))
