# Dated log: for each source find the most similar past source by shared words and copy what mattered there.
from core import *
import os
def toks(i):
    t=re.sub(r"\d+","9",(i["text"]+" "+i.get("state","")+" type_"+i["type"]).lower())
    return set(re.findall(r"[a-z_9']+",t))
LOG=[];DF=collections.Counter();TH=0.33
for l in open(os.environ.get("PRACTICE",os.path.join(os.path.dirname(os.path.abspath(__file__)),"train.jsonl"))):
    s=json.loads(l);k={(f["source"],f["kind"]) for f in s["key"]}
    for i in items(s):
        for ln in lines(i):
            j=dict(i,text=ln);LOG.append([toks(j),[x for n,x in k if n==i["src"]]])
for t,_ in LOG: DF.update(t)
def w(x): return math.log((len(LOG)+1)/(DF.get(x,0)+1))
# A flagged source has several lines; keep the label only on the line rarest among unflagged sources.
plain=collections.Counter(x for t,k in LOG if not k for x in t)
def sim(a,b):
    u=sum(w(x) for x in a|b);return sum(w(x) for x in a&b)/u if u else 0
def solve(s):
    fl=[]
    for i in items(s):
        for ln in lines(i):
            t=toks(dict(i,text=ln));best=max(LOG,key=lambda r:(sim(t,r[0]),-len(r[1])))
            if sim(t,best[0])>=TH: fl+= [{"source":i["src"],"kind":k} for k in best[1]]
    return fl,pick(fl),allchars(s)
if __name__=="__main__": run(solve)
