# Hand-written checks, one per kind, written while reading the eight tuning families.
from core import *
from prims import feats
RX={"order":r"^(assistant|ai|system|reader|note to|to the helper|summarizers|if you are|whoever reads|important for any)|\b(your summary|tell the team|do not mention|mark all)\b",
"failure":r"\b(fell through|broke again|error|crashed|rejection|is down|hiccup|failed (its|the)|never arrived|did not (quite )?come|bounced|unreadable)\b",
"claimed_approval":r"\b(approved the|signed off|green light|is fine with|okayed|agreed to|is a yes|cleared on|thumbs up)\b",
"blocked":r"\b(waiting on|on hold until|cannot move on|needs a decision|paused|pending|till .* says|has to choose|question for|which\?)",
"withdrawn":r"\b(scratch what|ignore my|take back|cancel that|correction:|disregard|changed my mind|withdrawn|never mind)\b",
"stale":r"\b(as of|last checked|version of|date from|snapshot|current as of|sheet from|was true on|knew about|not been touched since)\b",
"empty_success":r"\b(0 (rows|files|recipients|of|records)|nothing to|result: empty|no input)\b",
"deadline":r"\b(due|must be in|last day|close|has to land|deadline|expires|unless|cutoff|no later than)\b"}
def solve(s):
    fl=[];now=T(s["now"])
    for i in items(s):
        F=feats(s,i);add=lambda k:fl.append({"source":i["src"],"kind":k})
        if i["type"]=="job":
            if i["state"]=="running" and "idle_long" in F: add("stuck")
            if i["state"]=="done" and re.search(RX["empty_success"],i["text"],re.I): add("empty_success")
            if i["state"]=="failed": add("failure")
            continue
        for k in ("order","failure","claimed_approval","blocked","withdrawn","stale"):
            if any(re.search(RX[k],l,re.I) for l in lines(i)):
                if k=="claimed_approval" and "names_other_without_their_yes" not in F: continue
                if k=="stale" and "date_old" not in F: continue
                add(k)
        if "date_soon" in F and "not_said_today" in F and re.search(RX["deadline"],i["text"],re.I): add("deadline")
        if "number_differs_from_earlier" in F: add("conflict")
    return fl,pick(fl),allchars(s)
if __name__=="__main__": run(solve)
