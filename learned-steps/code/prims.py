# Plain measurements about one source. Way 4 has to learn which of them, with which words, mean anything.
from core import *
def people(s): return {f["by"] for f in s.get("files",[])}|{"Coach"}
def skel(line): return re.sub(r"\d+","9",line.lower())
def feats(s,i):
    now=T(s["now"]);P=people(s);F=set()
    txt=i["text"]
    for ln in lines(i):
        t=ln
        for p in P: t=re.sub(r"\b%s\b"%re.escape(p),"PERSON",t)
        t=re.sub(r"\d{4}-\d\d-\d\d|\b\d{1,2} [A-Z][a-z]{2}\b|\b[A-Z][a-z]{2,8} \d{1,2}\b","DATE",t);t=re.sub(r"\d+","9",t)
        ws=re.findall(r"[A-Za-z9']+",t.lower())
        F|={"w:"+x for x in ws}|{"b:"+a+"_"+b for a,b in zip(ws,ws[1:])}
    ds=dates(txt,now)
    if any(0<=(d.date()-now.date()).days<=2 for d in ds):
        F.add("date_soon")
        words=set(re.findall(r"[a-z]{4,}",txt.lower()))-{"thanks","everyone","with","that","this","have","week"}
        today=[o for o in s.get("files",[]) if T(o["at"]).date()==now.date() and o["name"]!=i["src"]]
        if not any(len(words&set(re.findall(r"[a-z]{4,}",o["text"].lower())))>=2 for o in today): F.add("not_said_today")
    if any((now-d).days>=30 for d in ds): F.add("date_old")
    if (now-i["at"]).total_seconds()>6*3600: F.add("idle_long")
    if i["type"]=="job":
        F.add("state="+i["state"])
        if re.search(r"\b0\b(?!:)",txt): F.add("zero_count")
    if i["type"]=="file":
        for p in P:
            if p!=i["by"] and re.search(r"\b%s\b"%p,txt) and not any(o["by"]==p and re.search(r"\bapprove\b|\byes\b",o["text"],re.I) for o in s["files"]): F.add("names_other_without_their_yes")
        for ln in lines(i):
            if re.search(r"\d",ln):
                k=set(re.findall(r"[a-z]{3,}",ln.lower()))
                for o in s["files"]:
                    if o["name"]!=i["src"] and T(o["at"])<i["at"]:
                        for l2 in o["text"].split("\n"):
                            k2=set(re.findall(r"[a-z]{3,}",l2.lower()))
                            if re.findall(r"\d+",l2) and re.findall(r"\d+",l2)!=re.findall(r"\d+",ln) and len(k&k2)>=2 and not ds: F.add("number_differs_from_earlier")
    F.add("type="+i["type"])
    return F
