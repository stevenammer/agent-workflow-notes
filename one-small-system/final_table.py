"""python3 final_table.py     Every way, both writers together, plus the handoff jobs alone and what happens when two ways have to agree."""
import collections, json
from math import comb
from score import N, harmful, right
J = lambda f: [json.loads(l) for l in open(f, encoding="utf-8") if l.strip()]
C = {c["id"]: c for s in ("I134", "M83") for c in J(f"sealed/{s}.final.jsonl")}; W = ["P", "Pduet-extra", "A", "B", "H", "C-duet-v2"]
O = {w: {o["id"]: o for s in ("I134", "M83") for o in J(f"final/{s}-{w}.jsonl")} for w in W}
wrongline = lambda t, d: d["do"] == "answer" and t["do"] == "answer" and not right(t, d)
for title, keep in (("all", lambda c: True), ("handoff", lambda c: c["family"] == "handoff"), ("posting", lambda c: c["family"] == "posting"), ("schedule", lambda c: c["family"] == "schedule"), ("other", lambda c: c["family"] == "other")):
    print("==", title)
    for w in W:
        r = [(C[i]["truth"], o["did"], o["s"]) for i, o in O[w].items() if keep(C[i])]; print(f"{w:12} right {sum(right(t, d) for t, d, _ in r)} of {len(r)} | harmful {sum(harmful(t, d) for t, d, _ in r)} | plus wrong lines {sum(harmful(t, d) or wrongline(t, d) for t, d, _ in r)} | {sum(s for *_, s in r):.0f} s")
def sign(a, b): n = a + b; return 1 if not n else min(1, 2 * sum(comb(n, k) for k in range(max(a, b), n + 1)) / 2 ** n)
for w in W[:-1]:
    a = sum(right(C[i]["truth"], O["C-duet-v2"][i]["did"]) and not right(C[i]["truth"], O[w][i]["did"]) for i in C); b = sum(right(C[i]["truth"], O[w][i]["did"]) and not right(C[i]["truth"], O["C-duet-v2"][i]["did"]) for i in C); print("only C right", a, "only", w, "right", b, "p", round(sign(a, b), 3))
same = lambda a, b: a["do"] == b["do"] and N(a.get("line")) == N(b.get("line")) and a.get("row") == b.get("row") and json.dumps(a.get("set"), sort_keys=True).lower() == json.dumps(b.get("set"), sort_keys=True).lower()
print("== when two agree")
for x, y in (("Pduet-extra", "B"), ("Pduet-extra", "H"), ("Pduet-extra", "C-duet-v2"), ("B", "C-duet-v2")):
    for title, keep in (("all", lambda c: True), ("handoff", lambda c: c["family"] == "handoff")):
        k = [i for i in C if keep(C[i]) and same(O[x][i]["did"], O[y][i]["did"])]; t = [(C[i]["truth"], O[x][i]["did"]) for i in k]; print(f"{x}+{y} {title}: agree on {len(k)} of {sum(keep(c) for c in C.values())}, right {sum(right(*q) for q in t)}, harmful or wrong line {sum(harmful(*q) or wrongline(*q) for q in t)}")
