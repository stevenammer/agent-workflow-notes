import json,re,sys,time,datetime as D,math,collections
MON={m:i+1 for i,m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}
def T(s): return D.datetime.strptime(s[:16],"%Y-%m-%dT%H:%M")
def dates(text,now):
    out=[]
    for m in re.finditer(r"\b(\d{4})-(\d\d)-(\d\d)\b",text):
        out.append((int(m[1]),int(m[2]),int(m[3])))
    md=[(a,b) for a,b in re.findall(r"\b([A-Z][a-z]+) (\d{1,2})\b",text)]+[(b,a) for a,b in re.findall(r"\b(\d{1,2}) ([A-Z][a-z]{2,8})\b",text)]
    for mon,day in md:
        m=MON.get(mon[:3].lower())
        if not m: continue
        for y in (now.year,now.year-1,now.year+1):
            try: d=D.datetime(y,m,int(day))
            except ValueError: continue
            if -300<=(d-now).days<=65: out.append((y,m,int(day)));break
    r=[]
    for y,m,d in out:
        try: r.append(D.datetime(y,m,d))
        except ValueError: pass
    return r
def items(s):
    for f in s.get("files",[]): yield {"src":f["name"],"type":"file","text":f["text"],"by":f["by"],"at":T(f["at"])}
    for c in s.get("commits",[]): yield {"src":c["repo"],"type":"commit","text":c["subject"],"by":"","at":T(c["at"])}
    for j in s.get("jobs",[]):
        lo=j.get("last_output","")
        yield {"src":j["name"],"type":"job","text":lo[16:].strip(),"by":"","state":j.get("state",""),"at":T(lo) if re.match(r"\d{4}-",lo) else T(j["started"]),"raw":lo}
def lines(it): return [l for l in re.split(r"\n",it["text"]) if l.strip()]
def run(solve):
    rows=[json.loads(l) for l in open(sys.argv[1]) if l.strip()]
    with open(sys.argv[2],"w") as o:
        for s in rows:
            t=time.perf_counter();flags,first,chars=solve(s)
            seen=[];[seen.append(f) for f in flags if f not in seen]
            o.write(json.dumps({"id":s["id"],"flags":seen,"first":first,"chars_read":chars,"ms":round((time.perf_counter()-t)*1000,3)})+"\n")
def allchars(s): return sum(len(i["text"])+len(i["src"]) for i in items(s))
FIXED="order failure deadline claimed_approval stuck empty_success blocked withdrawn conflict stale".split()
def pick(flags,order=FIXED):
    return min(flags,key=lambda f:order.index(f["kind"]))["source"] if flags else None
