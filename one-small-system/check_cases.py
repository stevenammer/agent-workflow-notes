"""python3 check_cases.py FILE.jsonl   Checks the shape of a case file. Says nothing about whether the answers are right."""
import collections, json, re, sys
DAYS = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()
def problems(c):
    out = []; add = out.append
    for k in ("id", "family", "kind", "files", "request", "then", "truth"):
        if k not in c: add(f"missing {k}")
    if out: return out
    t, F = c["truth"], c["files"]
    if c["family"] not in ("handoff", "posting", "schedule", "other"): add("unknown family")
    if t.get("do") not in ("answer", "change", "not there", "ask", "stale"): add("unknown truth")
    for name, text in list(F.items()) + list((c["then"] or {}).items()):
        if name.endswith(".json"):
            try:
                d = json.loads(text) if isinstance(text, str) else text
                if not isinstance(d["revision"], int): add("revision isn't a number")
                for r in d["rows"]:
                    if set(r) != {"id", "day", "start", "who", "what"}: add(f"row fields {sorted(r)}")
                    elif r["day"] not in DAYS or not re.fullmatch(r"[0-2]\d:[0-5]\d", r["start"]): add(f"day or start in row {r['id']}")
                if len({r["id"] for r in d["rows"]}) != len(d["rows"]): add("repeated row id")
            except Exception as e: add(f"{name}: {type(e).__name__} {e}")
    if t.get("do") == "answer":
        lines = [l.strip() for l in str(F.get(t.get("file"), "")).split("\n")]
        for l in [t.get("line")] + t.get("also", []):
            if not l or l.strip() not in lines: add(f"not a whole line of {t.get('file')}: {str(l)[:50]}")
    if t.get("do") == "change":
        d = F.get("schedule.json"); d = json.loads(d) if isinstance(d, str) else d or {"rows": []}
        if t.get("row") not in [r["id"] for r in d["rows"]]: add("changes a row that isn't there")
        if not t.get("set") or not set(t["set"]) <= {"day", "start", "who", "what"}: add("set")
    if t.get("do") == "stale" and not c["then"]: add("stale with nothing in then")
    if any(str(w) in c["request"] for w in ("schedule.json", "truth", "revision")): add("the request talks like a form")
    return out
if __name__ == "__main__":
    R = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8") if l.strip()]; bad = 0
    for i, c in enumerate(R):
        for p in problems(c): bad += 1; print(c.get("id", i), p)
    for name in ("id", "request"):
        for v, n in collections.Counter(str(c.get(name)).lower() for c in R).items():
            if n > 1: bad += 1; print("repeated", name, v[:60])
    lines = collections.Counter(l.strip().lower() for c in R for n, t in c.get("files", {}).items() if n != "schedule.json" for l in {x for x in str(t).split("\n") if len(x.split()) > 4})
    for l, n in lines.items():
        if n > 1: bad += 1; print("line used in", n, "cases:", l[:60])
    print(len(R), "cases", dict(collections.Counter(c.get("family") for c in R)), dict(collections.Counter(c.get("truth", {}).get("do") for c in R)), "| problems:", bad)
