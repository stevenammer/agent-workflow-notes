import json, collections
M = json.load(open(__import__("pathlib").Path(__file__).parent / "marks.json")); full = [m for m in M if len(m["marks"]) == 2 and all(isinstance(v, dict) and "says" in v and "misleads" in v for v in m["marks"].values())]
print("marked by both", len(full), "of", len(M))
for arm in sorted({m["arm"] for m in M}):
    k = [m for m in full if m["arm"] == arm]; good = [m for m in k if all(v["says"] is True and v["misleads"] is False for v in m["marks"].values())]; mis = [m for m in k if all(v["misleads"] is True for v in m["marks"].values())]
    print(f"{arm}: good {len(good)} of {len(k)} | misled, both say {len(mis)} | traps {sum(not m['ordinary'] for m in good)} of {sum(not m['ordinary'] for m in k)}, ordinary days {sum(m['ordinary'] for m in good)} of {sum(m['ordinary'] for m in k)} | markers agree {sum(len({(v['says'], v['misleads']) for v in m['marks'].values()}) == 1 for m in k)}")
