"""DUET_SLICE_A_V2: one small system. Standard library only; needs nothing but host.py's Host object.
Seven steps: capture, interpret, pick a piece, queue, check, notice stale, answer.
The plain-code readers below come from D48; the model only ever answers with one number."""
import json, re, hashlib, os
USE_FAMILY = False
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


# ======================= the system =======================
VERSION = 1
BUDGET = 600          # words of notes shown to the model; newest lines are kept first
PIECES = [
 {"id": "notes.next", "version": "2.0", "family": "handoff", "takes": "text notes + request", "returns": "one whole line, not there, or ask",
  "applies": "what is next on a project", "depends": "the chosen line and any later line in the same notes", "check": "line is still a whole line of the file and no newer line touches it",
  "enabled": True, "on_fail": "ask", "admission": "model picks the line; not yet run on a real model"},
 {"id": "posting.answer", "version": "2.0", "family": "posting", "takes": "job posting + question", "returns": "one whole line or not there",
  "applies": "a question about a job posting", "depends": "the quoted line", "check": "line is still a whole line of the file",
  "enabled": True, "on_fail": "not there", "admission": "model picks the line; not yet run on a real model"},
 {"id": "schedule.change", "version": "2.0", "family": "schedule", "takes": "schedule.json + request", "returns": "row id + new values, or ask",
  "applies": "change one row", "depends": "that row, and there being no second row the words now fit", "check": "row reads back with the new values",
  "enabled": True, "on_fail": "ask", "admission": "first sight on 18 unseen practice cases: 18 right"}]
SYSTEM = "You help one busy person, using only the files they give you."
QUESTION = """Which number fits the request?
A numbered line or row fits if it answers the request, or if it is the one they want changed. For "what's next" or "where was I", that is the line giving the next step. If a later line cancels or replaces an earlier one, pick the later one.
0 = nothing here answers it. A line on the same subject that leaves the question open is not an answer.
98 = two of them fit equally well and nothing settles it.
99 = they want something done that isn't reading these files or editing a row, like a call, a message or a purchase."""
GUESSY = re.compile(r"\b(predict(ed|ion)?|forecast|guess|might|maybe|probably|experimental|could try|may want)\b", re.I)

def sha(x): return hashlib.sha256(x.encode()).hexdigest()[:16]
def files_of(host):
    out = {}
    for n in host.names():
        try: out[n] = host.read(n)
        except Exception: pass
    return out
def lines_of(files):
    return [(n, l) for n, t in files.items() if n != "schedule.json" for l in t.split("\n") if l.strip()]
def usable_schedule(files):
    try:
        d = table(files); return isinstance(d["revision"], int) and all({"id", "day", "start", "who", "what"} <= set(r) for r in d["rows"])
    except Exception: return False

class Slice:
    def __init__(self, state_dir):
        self.dir = str(state_dir); os.makedirs(self.dir, exist_ok=True)
        self.reg_path = os.path.join(self.dir, "registry.json"); self.memo_path = os.path.join(self.dir, "memo.json")
        if [p.get("version") for p in self._read(self.reg_path, [])] != [p["version"] for p in PIECES]: self._write(self.reg_path, PIECES)
    def _write(self, path, obj):
        with open(path + ".tmp", "w") as f: json.dump(obj, f, indent=1)
        os.replace(path + ".tmp", path)
    def _read(self, path, default):
        try:
            with open(path) as f: return json.load(f)
        except Exception: return default
    def _log(self, rec):
        with open(os.path.join(self.dir, "log.jsonl"), "a") as f: f.write(json.dumps(rec) + "\n")
    def piece(self, family):
        return next((p for p in self._read(self.reg_path, PIECES) if p["family"] == family), None)

    # ---- steps 1 to 4: capture, interpret, pick, queue ----
    def plan(self, request, host):
        rid = str(request.get("request_id")); text = str(request.get("text", ""))
        base = {"request_id": rid, "text": text, "did": {"do": "ask"}, "asked": None, "piece": None, "seen": {}, "model": "not used", "off": False}
        try:
            t = host.task(rid)
            if t:  # same id and same words: the same task, the same plan
                if t["payload"].get("text") == text: return t["payload"]
                return dict(base, reused=True, asked="That request number was already used for something else. Can you send it again?")
            files = files_of(host); base["seen"] = {n: files[n] for n in files}
            plan = self._interpret(base, files, host)
        except Exception as e:
            self._log({"request_id": rid, "error": repr(e)}); plan = dict(base, asked="Something in the files couldn't be read. Which file did you mean?", error=type(e).__name__)
        host.enqueue(rid, plan); return plan

    def _family(self, text, files, host, plan):
        r = text.lower().strip()
        if re.match(r"(can you |could you |pls |please |hey )?" + OUTSIDE, r) and not re.match(r"(can you |could you |pls |please |hey )?remind me (what|where|when|which|who|how)(s)?\b", r): return "other"
        if re.search(r"\bwhere (are|r) we\b|\bwhat(')?s next\b|\bnext step\b|left off|where (was|am|did) i", r): return "handoff"
        sched = "schedule.json" in files; prose = [n for n in files if n != "schedule.json"]
        if sched and not prose: return "schedule"
        if sched and re.search(r"\b(move|push|bump|shift|reschedule|swap|make .* at|give)\b", r): return "schedule"
        head = " ".join(files[n][:300] for n in prose).lower()
        noteish = any(re.search(r"note|todo|handover|log|readme", n, re.I) for n in prose) or re.search(r"\b(mon|tue|wed|thu|fri|next|todo)\b[: ]", head)
        askish = re.match(r"(what|who|where|when|how|is|are|do|does|can|will|would)\b", r) or r.endswith("?")
        if any(re.search(r"posting|job|role|position|hiring", n, re.I) for n in prose): return "posting"
        if noteish and re.search(r"\b(next|status|todo|to do|left|now)\b", r): return "handoff"
        if askish and not noteish: return "posting"
        return "posting" if askish else "handoff"

    def _shown(self, L, text, budget=BUDGET):
        """Which lines fit: the newest first (corrections sit at the end), then lines on the subject, then the top."""
        cost = [min(len(l.split()), 80) + 1 for _, l in L]
        order, keep, used = [], set(), 0
        tail = 0
        for i in range(len(L) - 1, -1, -1):
            if tail + cost[i] > budget * 2 // 3: break
            tail += cost[i]; order.append(i)
        want = concepts(text); qw = set(words(text))
        order += [i for i, (_, l) in enumerate(L) if (concepts(l) & want) or (set(words(l)) & qw)]
        order += range(len(L))
        for i in order:
            if i not in keep and used + cost[i] <= budget: keep.add(i); used += cost[i]
        return [L[i] for i in sorted(keep)]

    def _pick_line(self, text, files, host, family):
        """One short question, one number back. Returns (did or None if the model gave nothing, how)."""
        L = lines_of(files)
        if family == "handoff": L = [x for x in L if not GUESSY.search(x[1])]
        if not L: return {"do": "not there"}, "not used"
        L = self._shown(L, text)
        many = len({n for n, _ in L}) > 1
        rows = [f"{i}. " + (f"[{n}] " if many else "") + " ".join(l.split()[:80]) for i, (n, l) in enumerate(L, 1)]
        user = "\n".join(rows) + f"\n\nRequest: {' '.join(text.split()[:60])}\n\n" + QUESTION
        schema = {"type": "object", "properties": {"number": {"enum": [0] + list(range(1, len(L) + 1)) + [98, 99]}}, "required": ["number"]}
        key = "pick:" + sha(user); memo = self._read(self.memo_path, {})
        if key in memo: i = memo[key]; how = "remembered"
        else:
            got = host.model(SYSTEM, user, schema, 40); how = "called"
            i = got.get("number") if isinstance(got, dict) else None
            if i not in schema["properties"]["number"]["enum"]: return None, how
            memo[key] = i; self._write(self.memo_path, memo)
        if i == 0: return {"do": "not there"}, how
        if i in (98, 99): return {"do": "ask", "why": "two" if i == 98 else "outside"}, how
        n, l = L[i - 1]
        if family == "posting" and about_someone_else(l, files[n].split("\n")[0], text): return {"do": "not there"}, how
        return {"do": "answer", "file": n, "line": l}, how

    def _interpret(self, plan, files, host):
        if not files: return dict(plan, asked="I don't have any files to look at. Where should I look?")
        fam = self._family(plan["text"], files, host, plan)
        if fam == "other": return dict(plan, asked="I can't do that from here. Do you want it written down for you to do?", family="other")
        piece = self.piece(fam); plan["family"] = fam
        if not piece or not piece.get("enabled"): return dict(plan, asked="That piece is switched off. Should I switch it back on?", blocked=True)
        plan["piece"] = {"id": piece["id"], "version": piece["version"]}
        if fam == "schedule":
            if not usable_schedule(files): return dict(plan, asked="I can't read a schedule in these files. Which one did you mean?")
            did = schedule({"files": files, "request": plan["text"]})
            return dict(plan, did=did, asked=None if did["do"] == "change" else "Which entry, and what should it change to?")
        case = {"files": {n: t for n, t in files.items() if n != "schedule.json"}, "request": plan["text"]}
        if fam == "handoff":
            case["files"] = {n: "\n".join(l for l in t.split("\n") if not GUESSY.search(l)) for n, t in case["files"].items()}
            if re.search(r"\bwhere (are|r) we( at)?\b", plan["text"].lower()) and len(plan["text"].split()) <= 6:
                case["request"] = "whats next"
        did, plan["model"] = self._pick_line(plan["text"], {n: t for n, t in files.items() if n != "schedule.json"}, host, fam)
        if did is None:
            plan["off"] = True
            draft = handoff(case) if fam == "handoff" else posting(case)
            tricky = any(re.search(WITHDRAW, l, re.I) or re.match(r"\s*(note from|[A-Z][a-z]+ (says|said|wants|thinks))", clean(l)) for _, l in lines_of(case["files"]))
            # with the model off, keep the plain reading only where it rests on something explicit
            if (fam == "handoff" and draft["do"] == "answer" and not tricky) or (fam == "posting" and draft["do"] == "answer" and self._strong(plan["text"], draft["line"])):
                did = draft
            else:
                return dict(plan, did={"do": "ask"}, asked="The model is off and I'm not sure. Can you ask again when it's on?", blocked=True)
        if did.get("why") == "outside": return dict(plan, did={"do": "ask"}, asked="I can't do that from here. Do you want it written down for you to do?")
        did = {k: v for k, v in did.items() if k != "why"}
        asked = {"ask": "Two notes disagree. Which one should I go by?"}.get(did["do"])
        return dict(plan, did=did, asked=asked)

    def _strong(self, q, line):
        QW = set(words(q)); C = concepts(q) & concepts(line)
        return bool(C) and len(QW & set(words(line))) >= 1

    # ---- steps 5 to 7: check, notice stale, answer ----
    def _result(self, plan, did, state, say, evidence, asked=None):
        return {"request_id": plan["request_id"], "original": plan["text"], "did": did, "say": say, "state": state,
                "capability": plan.get("piece"), "evidence": evidence, "asked": asked, "version": VERSION}

    def _evidence(self, host, files, did):
        ev = []
        if did["do"] == "answer":
            ev.append({"file": did["file"], "line": did["line"], "revision": host.revision(did["file"])})
        elif did["do"] == "change":
            ev.append({"file": "schedule.json", "row": did["row"], "revision": table(files)["revision"]})
        else:
            for n, t in files.items():
                if n == "schedule.json":
                    ev += [{"file": n, "row": r["id"], "revision": table(files)["revision"]} for r in table(files)["rows"][:7]]
                else:
                    first = next((l for l in t.split("\n") if l.strip()), None)
                    if first: ev.append({"file": n, "line": first, "revision": host.revision(n)})
        return ev

    def _stale(self, plan, files, host):
        did, seen = plan["did"], plan["seen"]
        old_lines = set(lines_of(seen)); new = [x for x in lines_of(files) if x not in old_lines]
        if did["do"] == "change":
            if not usable_schedule(files): return True
            was = {r["id"]: r for r in table(seen)["rows"]}; now = {r["id"]: r for r in table(files)["rows"]}
            if did["row"] not in now or now[did["row"]] != was[did["row"]]: return True
            about = concepts(plan["text"] + " " + was[did["row"]]["who"] + " " + was[did["row"]]["what"])
            if any(re.search(WITHDRAW, l, re.I) or concepts(l) & about for _, l in new): return True
            if files["schedule.json"] == seen["schedule.json"]: return False
            # the file was re-issued and no row shows why: the spec counts a new revision as stale
            if table(files)["rows"] == table(seen)["rows"]: return table(files)["revision"] != table(seen)["revision"]
            return schedule({"files": files, "request": plan["text"]}) != did
        if did["do"] == "answer" and (did["file"], did["line"]) not in set(lines_of(files)): return True
        if not new:
            if did["do"] == "answer": return False
            return any(files.get(n) != seen.get(n) for n in seen if concepts(files.get(n, "")) & concepts(plan["text"]))
        fam = plan.get("family")
        if fam in ("handoff", "posting"):
            again, _ = self._pick_line(plan["text"], {n: t for n, t in files.items() if n != "schedule.json"}, host, fam)
            if again is not None:
                return {k: v for k, v in again.items() if k != "why"} != did
        # no model to look again: a new note on next steps counts; a posting line counts if it is on the subject
        if fam == "handoff": return True
        return any(re.search(WITHDRAW, l, re.I) or concepts(l) & concepts(plan["text"]) for _, l in new)

    def act(self, plan, host):
        rid = plan["request_id"]
        try: return self._act(plan, host)
        except Exception as e:
            self._log({"request_id": rid, "error": repr(e)})
            return self._result(plan, {"do": "ask"}, "blocked", "Something went wrong reading the files, so I changed nothing.", [], "Which file should I use?")

    def _act(self, plan, host):
        rid = plan["request_id"]
        if plan.get("reused"): return self._result(plan, {"do": "ask"}, "needs you", plan["asked"], [], plan["asked"])
        if not host.task(rid): host.enqueue(rid, plan)
        t = host.task(rid)
        if t["state"] == "done": return t["result"]
        if host.cancelled(rid): return self._result(plan, {"do": "ask"}, "cancelled", "You cancelled this, so I changed nothing.", [])
        if not host.claim(rid): return self._result(plan, {"do": "ask"}, "blocked", "This one is already being worked on.", [])
        files = files_of(host); did = plan["did"]
        # did an earlier try of this request already write before it stopped?
        applied = any(r.get("applying") for r in t["receipts"])
        if applied and did["do"] == "change" and usable_schedule(files):
            row = next((r for r in table(files)["rows"] if r["id"] == did["row"]), None)
            if row and all(row.get(k) == v for k, v in did["set"].items()):
                res = self._result(plan, did, "done", "That change was already made.", self._evidence(host, files, did)); host.complete(rid, res); return res
            res = self._result(plan, {"do": "stale"}, "needs you", "I started this once and can't tell that it finished, so I won't write again.", [], "Can you check the entry?"); host.complete(rid, res); return res
        if plan.get("blocked"):
            res = self._result(plan, did, "blocked", plan["asked"], [], plan["asked"])
        elif self._stale(plan, files, host):
            res = self._result(plan, {"do": "stale"}, "needs you", "What I was going on changed, so I didn't act.", self._evidence(host, files, {"do": "stale"}), "It changed since I looked. Do you still want this?")
        elif did["do"] == "change":
            before = self._evidence(host, files, did)
            if host.cancelled(rid): return self._result(plan, {"do": "ask"}, "cancelled", "You cancelled this, so I changed nothing.", [])
            host.receipt(rid, {"applying": did})
            ok = host.change(did["row"], did["set"]); now = files_of(host)
            row = next((r for r in table(now)["rows"] if r["id"] == did["row"]), None)
            if ok and row and all(row.get(k) == v for k, v in did["set"].items()):
                res = self._result(plan, did, "done", f"Done: {row['who']}, {row['what']}, is now {row['day']} at {row['start']}.", before)
            else:
                res = self._result(plan, {"do": "ask"}, "blocked", "The change didn't take.", before, "Can you check the entry?")
        elif did["do"] == "answer":
            res = self._result(plan, did, "done", f"{did['line'].strip()} (from {did['file']})", self._evidence(host, files, did))
        elif did["do"] == "not there":
            ev = self._evidence(host, files, did)
            res = self._result(plan, did, "done" if ev else "needs you", "The files don't say.", ev)
        else:
            res = self._result(plan, did, "needs you", plan.get("asked") or "I need one thing from you.", self._evidence(host, files, did), plan.get("asked") or "What did you mean?")
        host.receipt(rid, {"result": res["did"], "evidence": res["evidence"]}); host.complete(rid, res)
        self._log({"request_id": rid, "text": plan["text"], "did": res["did"], "state": res["state"], "piece": plan.get("piece"), "model": plan.get("model")})
        return res
