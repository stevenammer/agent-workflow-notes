"""python3 join.py CASES KEYS OTHER_ANSWERS OUT    Joins a sealed set, drops cases two readers disagree on, or where my two documents disagreed. Prints counts only."""
import collections, json, re, sys
from score import right
from check_cases import problems
from run import sched
J = lambda f: [json.loads(l) for l in open(f, encoding="utf-8") if l.strip()]
C, K = J(sys.argv[1]), {k["id"]: k for k in J(sys.argv[2])}; O = {k["id"]: k["truth"] for k in J(sys.argv[3])} if sys.argv[3] != "-" else None
out, n = [], collections.Counter()
for c in C:
    k = K[c["id"]]; c = {**c, "then": c.get("then"), "kind": k.get("kind", ""), "truth": k["truth"]}; p = problems(c)
    if p: n["bad shape"] += 1; print("  shape:", c["id"], [x.split(":")[0] for x in p]); continue
    if O is not None:
        o = O.get(c["id"])
        if not o or not (right(c["truth"], o) or right(o, c["truth"])): n["readers disagree"] += 1; continue
    # stale only because something this request doesn't touch moved: the spec said stale, the build contract said carry on
    if c["truth"]["do"] == "stale" and "schedule.json" in (c["then"] or {}):
        a, b = ({r["id"]: r for r in sched(f)["rows"]} for f in (c["files"], c["then"])); moved = {i for i in {*a, *b} if a.get(i) != b.get(i)}
        if not moved: n["only the revision number moved"] += 1; continue
        said = c["request"].lower(); mine = lambda r: any(w in said for f in ("who", "what") for w in re.findall(r"[a-z]{3,}", r[f].lower()))
        if not any(mine(r) for i in moved for r in (a.get(i), b.get(i)) if r): n["only a row the request never mentions moved"] += 1; continue
    out.append(c)
if len(sys.argv) > 4: open(sys.argv[4], "w").write("".join(json.dumps(c, ensure_ascii=False) + "\n" for c in out))
print(sys.argv[1], "kept", len(out), "of", len(C), dict(n), dict(collections.Counter(c["family"] for c in out)), dict(collections.Counter(c["truth"]["do"] for c in out)))
