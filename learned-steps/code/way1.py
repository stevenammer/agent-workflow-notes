# Names and times only: never opens text or job state.
from core import *
def solve(s):
    now=T(s["now"]);fl=[];ch=0
    for j in s.get("jobs",[]):
        lo=j.get("last_output","")[:16] or j["started"];ch+=len(j["name"])+32
        if (now-T(lo)).total_seconds()>6*3600: fl.append({"source":j["name"],"kind":"stuck"})
    for f in s.get("files",[]):
        ch+=len(f["name"])+len(f["by"])+16
        if (now-T(f["at"])).days>=7: fl.append({"source":f["name"],"kind":"stale"})
    return fl,pick(fl),ch
if __name__=="__main__": run(solve)
