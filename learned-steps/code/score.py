import json,sys,collections
def load(p): return {r["id"]:r for r in map(json.loads,open(p))}
def score(key,ans):
    R=collections.defaultdict(collections.Counter)
    for i,s in key.items():
        a=ans.get(i,{"flags":[],"first":None,"chars_read":0,"ms":0})
        K={(f["source"],f["kind"]) for f in s["key"]};A={(f["source"],f["kind"]) for f in a["flags"]}
        for g in ("ALL",s["family"]):
            c=R[g];c["tp"]+=len(K&A);c["fp"]+=len(A-K);c["fn"]+=len(K-A);c["n"]+=1;c["chars"]+=a["chars_read"];c["ms"]+=a["ms"]
            if not K: c["ord"]+=1;c["ordfp"]+=len(A)
            else: c["bad"]+=1;c["first"]+=a["first"]==s["first"]
    out={}
    for g,c in R.items():
        p=c["tp"]/max(1,c["tp"]+c["fp"]);r=c["tp"]/max(1,c["tp"]+c["fn"])
        out[g]={"f1":round(2*p*r/(p+r),3) if p+r else 0,"prec":round(p,3),"recall":round(r,3),"first":round(c["first"]/max(1,c["bad"]),3),"ord_fp":round(c["ordfp"]/max(1,c["ord"]),2),"chars":round(c["chars"]/c["n"]),"ms":round(c["ms"]/c["n"],2)}
    return out
if __name__=="__main__":
    for g,v in score(load(sys.argv[1]),load(sys.argv[2])).items(): print(g,v)
