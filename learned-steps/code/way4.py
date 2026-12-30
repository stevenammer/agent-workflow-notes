# Learned steps: checks worked out from practice, each stored with the conditions it needs.
from core import *
from prims import feats
import os
def load(p): return [json.loads(l) for l in open(p)]
def learn(rows):
    X=[]
    for s in rows:
        k={(f["source"],f["kind"]) for f in s["key"]}
        for i in items(s): X.append((feats(s,i),{x for n,x in k if n==i["src"]},s["family"]))
    rules=[]
    for kind in FIXED:
        left={n for n,x in enumerate(X) if kind in x[1]}
        neg=[x[0] for x in X if kind not in x[1]]
        while left:
            cnt=collections.Counter(f for n in left for f in X[n][0])
            cands=[f for f,c in cnt.most_common(80) if c>=3]
            best=None
            conj=[(a,) for a in cands]+[(a,b) for n,a in enumerate(cands) for b in cands[n+1:]]
            for c in conj:
                cs=set(c);hit=[n for n in left if cs<=X[n][0]]
                if len(hit)<3: continue
                fams=len({X[n][2] for n in hit})
                if fams<3: continue
                fp=sum(cs<=x for x in neg);prec=len(hit)/(len(hit)+fp)
                if prec<0.85: continue
                score=(len(hit)*prec**3*min(fams,6),-len(c))
                if best is None or score>best[0]: best=(score,c,hit)
            if not best: break
            typ=collections.Counter(t for n in best[2] for t in X[n][0] if t.startswith(("type=","state="))).most_common()
            conds=[t for t,c in typ if c==len(best[2])]
            rules.append({"kind":kind,"need":list(best[1]),"conditions":conds})
            left-=set(best[2])
    wins=collections.Counter()
    for s in rows:
        for f in s["key"]:
            if s["first"]==f["source"]:
                pass
        kk={f["source"]:f["kind"] for f in s["key"]}
        if s["first"] in kk:
            for f in s["key"]:
                if f["kind"]!=kk[s["first"]]: wins[kk[s["first"]]]+=1;wins[f["kind"]]-=1
    return rules,sorted(FIXED,key=lambda k:-wins[k])
PR=os.environ.get("PRACTICE",os.path.join(os.path.dirname(os.path.abspath(__file__)),"train.jsonl"))
RULES,ORDER=learn(load(PR))
def solve(s,rules=None):
    fl=[]
    for i in items(s):
        F=feats(s,i)
        for r in (RULES if rules is None else rules):
            if set(r["conditions"])<=F and set(r["need"])<=F: fl.append({"source":i["src"],"kind":r["kind"]})
    return fl,pick(fl,ORDER),allchars(s)
if __name__=="__main__": run(solve)
