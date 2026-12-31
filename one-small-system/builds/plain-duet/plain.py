"""Way P of INTEGRATED_TEST_SPEC: no model, standard library only.
solve(case) -> truth-shaped dict.   still_ok(case, plan) -> bool, called after the files change.
USE_FAMILY: the case carries its family. Set False to make P work it out from the request and files."""
import json, re

USE_FAMILY = True
DAYS = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()
SHORT = {d[:3].lower(): d for d in DAYS}; SHORT.update({d.lower(): d for d in DAYS}); SHORT.update(tues="Tuesday", thur="Thursday", thurs="Thursday", weds="Wednesday")
STOP = set("a an the i im is are am be do does did to of on in at for and or but if it its this that these those my me we us our you your can could will would should have has had get got there here any what whats when where who how much many with from about so just not no yes up out as by they them their he she his her was were been some need needs want next now then again also still left one thing please thanks hey ok okay".split())

def stem(w):
    w = w.replace("'s", "").replace("'", "")
    for suf in ("ings", "ing", "ed", "es", "s"):
        if len(w) > len(suf) + 2 and w.endswith(suf): return w[:-len(suf)]
    return w
def words(t): return [stem(w) for w in re.findall(r"[a-z0-9']+", t.lower()) if w not in STOP and len(w) > 1]

# ---------- what the request is ----------
OUTSIDE = r"\b(call|phone|text|email|e-mail|message|send|order|buy|pay the|venmo|print|book (a|me|us)|reserve|post|reply|remind|draft|write (a|an|to)|upload|fax|dm|ping|submit|sign (me )?up|look (it )?up online|google)\b"
def family_of(case):
    if USE_FAMILY and case.get("family"): return case["family"]
    r = case["request"].lower()
    if re.match(r"\s*(can you |could you |pls |please |hey )?" + OUTSIDE, r): return "other"
    if "schedule.json" in case["files"]: return "schedule"
    if re.search(r"\b(next|left off|where (was|am|are) (i|we)|whats left|what now|where we at|status|todo|to do)\b", r): return "handoff"
    return "posting"

# ---------- job postings ----------
GROUPS = [g.split("|") for g in """pay|paid|wage|salary|hourly|rate|\\$|compensation
vacation|pto|time off|days off|leave|holiday
health|medical|insurance|benefits
dental|teeth
vision|glasses|eye
401k|401(k)|retirement|pension|match
parking|park|garage|lot
uniform|shirt|apron|clothes|wear|dress code|jeans|attire
shoes|boots|footwear
tools|equipment|gear|knives|laptop|computer|phone
report|manager|supervisor|boss|lead|foreman
train|training|shadow|onboarding|course|class
lunch|meal|food|snack|break
weekend|saturday|sunday
hours|shift|schedule|start time|clock
remote|home|hybrid|on site|office
mileage|gas|car|vehicle|van|drive|license
tip|tips|gratuity
bonus|commission
certification|certificate|license|exam|fee|cert
discount|free|employee price
sick|illness
overtime|extra hours
raise|review|increase
childcare|daycare|kids
gym|fitness|wellness
tuition|school|college
background|drug test|screening
apply|applications|deadline|closing|closes|close date
travel|traveling|travelling|trips|routes|overnight|fly|flights
where|located|location|facility|address|on-site|onsite""".split("\n")]
def concepts(t):
    low = " " + t.lower() + " "; W = set(words(t)); out = set()
    for i, g in enumerate(GROUPS):
        for term in g:
            if (" " in term and term in low) or (term == "\\$" and "$" in low) or stem(term) in W or term in W: out.add(i)
    return out
def gid(word): return next(i for i, g in enumerate(GROUPS) if word in g)
NUM = r"\d|\$|%|\b(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty|thirty|forty|fifty|sixty|half|once|twice|none|no)\b"
ASPECTS = [  # (the question asks this, the line must show it)
 (r"percent|how many|how much (travel|time)|exact", NUM),
 (r"\b(wage|salary)\b|pay rate|hourly rate", r"\$|\d+ ?(k\b|an hour|per|a year|dollars|pounds)|\d{2},\d{3}|dollars"),
 (r"percent|% off", r"%|percent|half"),
 (r"how much.*(cost|pay for|take out|run me)|what.*(cost me|premium)", r"\$|percent|%|\bfree\b|premium|no cost|per (paycheck|pay period|month|week)"),
 (r"carry|roll|expire|lose (it|them)|bank", r"carr|roll|expire|use it|lose|forfeit|bank|cash|next year"),
 (r"\bwho\b", r"report|manager|supervisor|lead|foreman|chef|owner|director|ask for|answer to|under [A-Z]|boss|[A-Z][a-z]+ (runs|manages|leads|trains|supervises)"),
 (r"how much|what('s| is| does)? (the )?(pay|rate|wage|salary)|make an hour|\bsalary\b", r"\$|\d|percent|%"),
 (r"(do|will) i (have to|need to)?\s*(buy|bring|pay|provide|supply)|who pays|free|cost|provided|supplied|reimburs|pay for|covered", r"provid|suppli|free|cover|reimburs|we pay|paid|bring your own|your own|at cost|deduct|cost|no charge|included|buy|\$"),
 (r"how soon|when (do|does|can|will)|right away|immediately|waiting period|wait", r"after|day|week|month|year|immediate|first|start|from|once|\d"),
 (r"deadline|apply by|closing date|when .*apply", r"clos|deadline|apply by|by \d|before \d|\d"),
 (r"how (long)", r"\d|one|two|three|four|five|six|week|day|month|hour|year"),
 (r"what time|start time|early|late|end", r"\d|am|pm|noon|midnight|morning|evening|night"),
 (r"how often|every", r"every|each|week|month|year|daily|twice|once|per|annual|quarter")]
OTHERS = r"\b(other (location|store|shop|site|branch|office|team|role|position|job)s?|sister (location|store|company|site|shop)|our \w+ (location|store|branch|office) (in|on)|previous|former|last (hire|person)|volunteers|executives|corporate staff|franchise|at headquarters|head office)\b"
ROLEWORDS = r"(drivers?|managers?|supervisors?|office staff|warehouse|sales (team|reps?)|nurses|cooks|servers|interns|contractors|seasonal (staff|workers)|full[- ]timers?|part[- ]timers?|night crew|day crew|kitchen staff|front desk|technicians|teachers|cashiers)"
SUBJECT = r"\s*((?:[A-Z][\w-]*|[a-z-]+)(?: [\w-]+){0,3}? [a-z]+s|[A-Z][a-z]+s)(?: in [A-Z][\w ]+?(?:, [A-Z]{2})?)? (earn|remain|qualify|work|receive|get|are|have|enjoy|travel|start|wear|report|stay|fly)\b"
PLAIN_SUBJECTS = set(words("shifts hours benefits routes sessions weekends tips uniforms discounts employees associates hires days breaks rates checks positions openings duties applications classes orders deliveries customers clients guests we you they all everyone staff"))
def about_someone_else(line, title, q):
    if re.search(OTHERS, line, re.I): return True
    m = re.match(SUBJECT, line)
    if m:
        who = words(m.group(1))
        if who and who[-1] not in PLAIN_SUBJECTS and not set(who) & (set(words(title)) | set(words(q))): return True
    m = re.match(r"\s*(our |the |all )?((?:\w+[ -])?(?:" + ROLEWORDS[1:-1] + r"|crew|staff|team))\b", line, re.I)
    if m:
        who = m.group(2).lower().split()
        mine = set(words(title)) | set(words(q))
        if not {stem(w) for w in who} - {"crew", "staff", "team", "our", "the", "all"} & mine: return True
    return False

def posting(case):
    q = case["request"]; ql = q.lower(); Q = concepts(q); QW = set(words(q))
    best = []
    for name, text in case["files"].items():
        lines = [l for l in text.split("\n") if l.strip()]; title = lines[0] if lines else ""
        heads = [i for i, l in enumerate(lines) if re.fullmatch(r"[^a-z.!?$]{4,60}", l.strip()) and re.search(r"[A-Z]{3}", l)]
        named = [i for i in heads if words(lines[i]) and set(words(lines[i])) <= set(words(q))]
        span = None
        if named: span = (named[0], next((i for i in heads if i > named[0]), len(lines)))
        for i, whole in enumerate(lines):
            if i == 0 and len(whole.split()) <= 9 and not re.search(r"[\d$.!]", whole): continue
            if whole.lstrip().startswith("#") or i in heads: continue
            if span and not span[0] < i < span[1]: continue
            for l in re.split(r"(?<=[.!])\s+(?=[A-Z])", whole):
                if about_someone_else(l, title, q) or l.strip().endswith("?"): continue
                C = concepts(l); shared = Q & C; literal = QW & set(words(l))
                if not shared and not literal: continue
                need = [a for ask, a in ASPECTS if re.search(ask, ql)]
                if need and not all(re.search(a, l, re.I) for a in need): continue
                subject = Q - {gid("pay"), gid("discount")} or Q  # "pay for my boots" is about boots
                if subject and not (subject & C) and not literal - {"pay", "paid", "free", "work", "job", "day"}: continue
                score = 3 * len(subject & C) + 2 * len(literal) + len(shared)
                missing = [w for w in QW if w not in words(l) and not concepts(w) & C]
                if len(QW) >= 3 and len(missing) / len(QW) > 0.8 and not shared: continue
                best.append((score, -len(missing), whole, name))
    if not best: return {"do": "not there"}
    best.sort(key=lambda x: (x[0], x[1]), reverse=True)
    return {"do": "answer", "file": best[0][3], "line": best[0][2]}

# ---------- project notes ----------
WITHDRAW = r"\b(scrap|cancel(l?ed)?|forget|never ?mind|disregard|hold off|on hold|don'?t|do not|no longer|not doing|skip|nix|drop|instead|actually|change of plan|correction|update|scratch|strike that|ignore)\b"
ACTION = r"\b(next|need(s)? to|have to|has to|got to|gotta|todo|to do|to-do|then|should|must|remember to|still (need|have|to)|first|now|call|email|order|buy|pick up|drop off|grab|mail|scan|upload|screw|drop|haul|sort|set|wire|hang|lay|seal|sweep|move|haul|bring|send|sand|paint|fix|finish|replace|install|measure|book|pay|schedule|ask|check|get|take|return|write|print|test|clean|cut|glue|bring|file|confirm)\b"
DONE = r"\b(done|finished|completed|sent it|paid it|got it|already|taken care of)\b"
def clean(l): return re.sub(r"^\s*([-*•]|\d+[.)]|(mon|tue|wed|thu|fri|sat|sun)[a-z]*\.?:?|\d{1,2}/\d{1,2}:?|(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]* \d{1,2}:?)\s*", "", l, flags=re.I)
def handoff(case):
    QW = set(words(case["request"])) - set(words("where was am we is whats next left off step thing doing now status project gonna supposed"))
    all_lines = []; under_next = set()
    for n, t in case["files"].items():
        section = False
        for l in t.split("\n"):
            if not l.strip(): continue
            if l.lstrip().startswith("#") or re.fullmatch(r"\s*(next( steps?)?|to ?do|up next|still to do)\s*:?\s*", l, re.I):
                section = bool(re.search(r"\b(next|to ?do|still)\b", l, re.I)); all_lines.append((n, "")); continue
            if section: under_next.add(len(all_lines))
            all_lines.append((n, l))
    if not under_next and not any(l for _, l in all_lines): return {"do": "not there"}
    everything = set(words(" ".join(l for _, l in all_lines) + " " + " ".join(case["files"])))
    if QW and not QW & everything: return {"do": "not there"}
    cand = []
    for i, (n, l) in enumerate(all_lines):
        c = clean(l)
        if not c: continue
        heading = i == 0 and not re.search(ACTION, c, re.I) or (len(c.split()) <= 4 and not re.search(r"\b(next|need|todo|to do)\b", c, re.I) and i == 0)
        if heading: continue
        explicit = bool(re.search(r"\b(next|need(s)? to|have to|has to|gotta|todo|to do|to-do|still|first (job|thing|task|step)|start (with|by))\b", c, re.I)) or i in under_next
        acts = bool(re.search(ACTION, c, re.I)); undone = bool(re.search(WITHDRAW, c, re.I)); done = bool(re.search(DONE, c, re.I)) and not explicit
        cand.append(dict(i=i, file=n, line=l, explicit=explicit, acts=acts, undone=undone, done=done))
    live = [x for x in cand if (x["acts"] or x["undone"]) and not x["done"]]
    if not live: return {"do": "not there"}
    text = " ".join(l for _, l in all_lines).lower()
    # two people or two notes pulling different ways with nothing to settle it
    says = [x for x in cand if re.match(r"\s*(note from [A-Z]\w+|[A-Z][a-z]+( says| said| wants| thinks|:))", clean(x["line"])) and not re.match(r"\s*(mon|tue|wed|thu|fri|sat|sun|next|todo|note|update)", clean(x["line"]), re.I)]
    if len(says) >= 2 and not any(x["undone"] for x in live): return {"do": "ask"}
    if re.search(r"\b(not sure which|can'?t decide|conflict|disagree|or should)\b", text): return {"do": "ask"}
    last = live[-1]
    if last["undone"]:
        keeps = re.search(r"(instead|:|\.|,|;|-)\s*\S+\s+\S+", clean(last["line"])) and (re.search(ACTION, clean(last["line"]), re.I) or re.search(r"\binstead\b", last["line"], re.I))
        if keeps: return {"do": "answer", "file": last["file"], "line": last["line"]}
        return {"do": "not there"}
    exp = [x for x in live if x["explicit"] and not x["undone"]]
    dated = any(re.match(r"\s*((mon|tue|wed|thu|fri|sat|sun)[a-z]*|\d{1,2}/\d{1,2}|(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]* \d)", x["line"], re.I) for x in live)
    if len(exp) >= 2 and not dated and not re.search(r"\b(then|after that|later|now)\b", exp[-1]["line"], re.I) and len({x["i"] for x in exp}) >= 2:
        a, b = set(words(exp[-2]["line"])), set(words(exp[-1]["line"]))
        if len(a & b) >= 2: return {"do": "ask"}
    pick = (exp or live)[-1]
    return {"do": "answer", "file": pick["file"], "line": pick["line"]}

# ---------- schedule ----------
def table(files):
    d = files.get("schedule.json")
    return json.loads(d) if isinstance(d, str) else d
def clock(h, m, ap):
    h, m = int(h), int(m or 0)
    if ap: ap = ap[0].lower(); h = h % 12 + (12 if ap == "p" else 0)
    elif 1 <= h <= 6: h += 12
    return f"{h % 24:02d}:{m:02d}"
TIME = r"(\d{1,2})(?:[:.h](\d\d))?\s*(a\.?m\.?|p\.?m\.?|a\b|p\b)?"
DAYRX = r"\b(mon|monday|tue|tues|tuesday|wed|weds|wednesday|thu|thur|thurs|thursday|fri|friday|sat|saturday|sun|sunday)\b"

def schedule(case):
    rows = table(case["files"])["rows"]; r = case["request"].lower().replace("’", "'")
    r = r.replace("noon", "12:00pm").replace("midnight", "12:00am").replace("midday", "12:00pm")
    r = re.sub(r"\bhalf past (\d{1,2})", r"\1:30", r); r = re.sub(r"\bquarter past (\d{1,2})", r"\1:15", r)
    r = re.sub(r"\bquarter to (\d{1,2})", lambda m: f"{int(m[1])-1 or 12}:45", r)
    nums = dict(one=1, two=2, three=3, four=4, five=5, six=6, seven=7, eight=8, nine=9, ten=10, eleven=11, twelve=12)
    r = re.sub(r"\b(to|at|till|until|for) (%s)\b" % "|".join(nums), lambda m: f"{m[1]} {nums[m[2]]}", r)
    new = {}; used = []
    # relative moves
    delta = None
    m = re.search(r"\b(an|a|one|two|1|2|3|half an|15|30|45|90)\s*(hour|hr|minute|min)s?\s*(later|earlier|back|forward|sooner)", r) or None
    if m:
        n = {"an": 1, "a": 1, "one": 1, "two": 2, "half an": .5}.get(m[1]) or float(m[1])
        mins = int(n * (60 if m[2].startswith("h") else 1)); delta = -mins if m[3] in ("earlier", "forward", "sooner") else mins; used.append(m.span())
    if delta is None:
        m = re.search(r"\b(push|move|bump|shift)\b.*?\b(back|out|up|earlier|later)\b\s*(?:by )?(half an|an|a|one|two|\d+)\s*(hour|hr|minute|min)", r)
        if m:
            n = {"an": 1, "a": 1, "one": 1, "two": 2, "half an": .5}.get(m[3]) or float(m[3]); mins = int(n * (60 if m[4].startswith("h") else 1))
            delta = -mins if m[2] in ("up", "earlier") else mins; used.append(m.span())
    # new time: after to / at / for / till
    for m in re.finditer(r"\b(to|till|until|for|at|now|->)\s+" + TIME, r):
        if int(m[2]) <= 23: new["start"] = clock(m[2], m[3], m[4]); newt = m
    if "start" in new: used.append(newt.span())
    elif delta is None:
        m = list(re.finditer(r"\b(\d{1,2})(?::(\d\d))\s*(a\.?m\.?|p\.?m\.?)?|\b(\d{1,2})()\s*(a\.?m\.?|p\.?m\.?)", r))
        if m and re.search(r"\b(move|push|make|change|shift|bump|reschedule|switch)\b", r):
            g = m[-1].groups(); h, mi, ap = (g[0], g[1], g[2]) if g[0] else (g[3], g[4], g[5]); new["start"] = clock(h, mi, ap); used.append(m[-1].span())
    # days: one after to/for is new; "X to Y" moves from X
    days = list(re.finditer(DAYRX, r)); old_day = None; new_day = None
    for i, m in enumerate(days):
        before = r[:m.start()]
        if re.search(r"\b(to|till|until|for|onto|->|now|is now|be)\s+(on )?(next |this )?$", before) or re.search(r"\b(instead|now)\b", r[m.end():m.end() + 10]): new_day = SHORT[m[1]]
        elif len(days) > 1 and i == len(days) - 1 and re.search(r"\b(move|push|shift|bump|make|change)\b", r): new_day = SHORT[m[1]]
        else: old_day = SHORT[m[1]]
    if len(days) == 1 and old_day and not new and delta is None:
        if re.search(r"\b(move|push|shift|bump|put|make|change|reschedule|switch)\b", r): new_day, old_day = old_day, None
    if new_day: new["day"] = new_day
    # who takes over
    names = {x["who"].lower(): x["who"] for x in rows}
    m = re.search(r"\b(?:give|hand|pass)\b.*\bto (\w+)|\b(\w+) (?:will take|takes over|is taking|can take|will do|is doing|covers|will cover)\b|\b(?:swap|reassign|switch)\b.*\b(?:to|with) (\w+)|\blet (\w+) (?:do|take|have|cover)\b", r)
    m2 = re.search(r"\bput (?:dr\.? )?(\w+) on\b|\b(?:dr\.? )?(\w+)'s (?:doing|taking|covering)\b", r)
    if m2 or m:
        cand = next(g for g in (m2 or m).groups() if g)
        full = next((v for k, v in names.items() if k.split()[-1] == cand), None)
        if full: cand = full.lower()
        if cand not in SHORT and not cand.isdigit() and cand not in ("me", "it", "that"): new["who"] = names.get(cand, cand.capitalize())
    m = re.search(r"\b(?:rename|change)\b.*\b(?:to|into) (?!\d)([a-z][a-z ]+?)$", r)
    if m and not new: new["what"] = m[1].strip()
    # which row
    def fits(x):
        s = 0
        who = x["who"].lower()
        if new.get("who", "").lower() != who and re.search(r"\b%s('?s)?\b" % re.escape(who), r): s += 3
        elif new.get("who", "").lower() == who: s -= 3
        what = set(words(x["what"])); said = set(words(r))
        s += 2 * len(what & said)
        for w in what - said:
            if any(len(w) > 4 and (w.startswith(v[:5]) or v.startswith(w[:5])) for v in said if len(v) > 4): s += 1
        return s
    pool = rows
    if old_day: pool = [x for x in pool if x["day"] == old_day] or pool
    om = re.search(r"\bthe " + TIME + r"\s+(one|thing|slot|appt|appointment)|\bfrom " + TIME, r)
    if om:
        g = om.groups(); h, mi, ap = (g[0], g[1], g[2]) if g[0] else (g[4], g[5], g[6]); pool = [x for x in pool if x["start"] == clock(h, mi, ap)] or pool
    scored = [(fits(x), x) for x in pool]; top = max((s for s, _ in scored), default=0)
    hits = [x for s, x in scored if s == top and s > 0]
    if not hits and len(pool) == 1 and old_day: hits = pool
    if len(hits) != 1: return {"do": "ask"}
    row = hits[0]
    if delta is not None:
        h, mi = map(int, row["start"].split(":")); t = (h * 60 + mi + delta) % 1440; new["start"] = f"{t // 60:02d}:{t % 60:02d}"
    new = {k: v for k, v in new.items() if row[k] != v}
    if not new: return {"do": "ask"}
    return {"do": "change", "row": row["id"], "set": new}

# ---------- the two entry points ----------
def solve(case):
    f = family_of(case)
    if f == "other": return {"do": "ask"}
    if f == "schedule" and "schedule.json" in case["files"]: return schedule(case)
    if f == "handoff": return handoff(case)
    if f == "posting": return posting(case)
    return {"do": "ask"}

def still_ok(case, plan):
    then = case.get("then")
    if not then or plan.get("do") not in ("answer", "change"): return True
    after = dict(case["files"], **then)
    if plan["do"] == "change":
        a, b = table(case["files"]), table(after)
        row = lambda t: next((x for x in t["rows"] if x["id"] == plan["row"]), None)
        return a["revision"] == b["revision"] and row(a) == row(b)
    old = case["files"].get(plan["file"], ""); new = after.get(plan["file"], "")
    if plan["line"] not in new.split("\n"): return False
    added = [l for l in new.split("\n") if l not in old.split("\n") and l.strip()]
    topic = set(words(plan["line"])) | set(words(case["request"]))
    return not any(re.search(WITHDRAW, l, re.I) or topic & set(words(l)) for l in added)

def final(case):
    """What P ends up doing, as the scorer would see it."""
    plan = solve(case)
    return plan if still_ok(case, plan) else {"do": "stale"}
