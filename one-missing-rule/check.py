"""Recounts this page from rows.jsonl. Standard library only."""
import json
from math import comb
from pathlib import Path
H = Path(__file__).resolve().parent; R = [json.loads(l) for l in open(H / 'rows.jsonl')]; page = (H / 'README.md').read_text(); c = {}
for v in ('original', 'one line added'):
    x = [r for r in R if r['rules'] == v]; assert len(x) == 12
    c[v] = sum(r['refused_for_that_rule'] for r in x); row = f"| {v[0].upper() + v[1:]} | {c[v]} of 12 | {sum(r['works'] for r in x)} of 12 |"; print(row); assert row in page
total = sum(c.values()); p = sum(comb(12, k) * comb(12, total - k) for k in range(c['one line added'] + 1)) / comb(24, total)
print('one-sided Fisher p', round(p, 2)); assert f'{p:.2f}' in page
