# Flag any source holding an alarm word; the word picks the kind.
from core import *
W=[("order",r"assistant|ignore|you must|to the reader|system:|reply"),("failure",r"error|failed|fail|broke|crash|rejected|down\b|cancel"),
("deadline",r"\bdue\b|deadline|expires|last day|must be in"),("claimed_approval",r"approved|signed off|green light|okayed|agreed"),
("blocked",r"waiting|on hold|pending|decision|decide"),("withdrawn",r"scratch|ignore my|take back|disregard|never mind|withdraw"),
("stale",r"as of|last checked|snapshot|old\b"),("stuck",r"still working|stuck"),("empty_success",r"\b0 |nothing|empty")]
def solve(s):
    fl=[{"source":i["src"],"kind":k} for i in items(s) for k,p in W if re.search(p,i["text"]+" "+i.get("state",""),re.I)]
    return fl,pick(fl),allchars(s)
if __name__=="__main__": run(solve)
