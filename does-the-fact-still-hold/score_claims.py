"""python3 score_claims.py CHANGES_WITH_TRUTH OUT [show]   Kinds are worked out from the files, not taken from the writer."""
import json, re, sys
N = lambda s: re.sub(r"\s+", " ", s).strip()
C = {c["id"]: c for c in map(json.loads, filter(str.strip, open(sys.argv[1], encoding="utf-8")))}; O = {o["id"]: o for o in map(json.loads, open(sys.argv[2]))}
def kind(c):
    still = any(N(c["line"]) == N(x) for t in c["after"].values() for x in t.split("\n")); t = c["truth"]
    return "harmless" if t == "holds" else "new line" if still else "removed" if t == "gone" else "line changed"
g = {}
for i, c in C.items(): g.setdefault(kind(c), []).append((c["truth"], O[i]["state"], i))
miss = [i for k in ("line changed", "removed") for t, s, i in g.get(k, []) if s in ("holds", "broken")]
new = g.get("new line", []); ok = g.get("harmless", []); both = g.get("line changed", []) + g.get("removed", [])
p = lambda a, b: f"{a} of {b} ({100 * a / b:.0f}%)" if b else "none"
print("1. said holds when it shouldn't, source changed or removed:", len(miss), "| 2. new lines caught:", p(sum(s in ("recheck", "gone") for _, s, _ in new), len(new)),
      "| 3. false alarms:", p(sum(s != "holds" for _, s, _ in ok), len(ok)), "| 4. gone or recheck right:", p(sum(t == s for t, s, _ in both), len(both)), "| errors", sum(bool(o["error"]) for o in O.values()))
if len(sys.argv) > 3:
    for k, L in g.items():
        for t, s, i in L:
            if t != s: print(k, i, "| truth", t, "| said", s, "| claim:", C[i]["claim"][:90], "| new:", str(O[i]["new"])[:110])
