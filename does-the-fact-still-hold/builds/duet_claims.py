"""DUET_CLAIMS: facts tied to the line that said so, rechecked when notes change.
Python 3.10, standard library only, no model, no network. Writes only inside state_dir."""
import difflib, hashlib, json, os, re

class ClaimsDamaged(Exception):
    """The saved record can't be trusted. Nothing is reset."""

STOP = set("""a an the and or but if then so of to in on at for from with by as is are was were be been being am do does did
it its this that these those there here i we you he she they me my our your his her their them us will would can could
should shall may might must have has had need needs use uses using get gets got put new now just also still very too
some any all more most other one two than into out up down off over about after before when what which who how why
let lets going go goes make makes made take takes please note notes""".split())
# words that say an earlier statement is being changed or dropped
CUE = re.compile(r"\b(not|no longer|no more|never ?mind|cancel\w*|scratch|forget|disregard|ignore|drop\w*|instead|actually|correction|"
    r"update[ds]?|wrong|mistake\w*|chang\w*|switch\w*|replac\w*|swap\w*|rather|moved|move it|postpon\w*|resched\w*|push\w*|bump\w*|"
    r"delay\w*|call\w* off|don'?t|do not|won'?t|can'?t|cannot|isn'?t|aren'?t|wasn'?t|doesn'?t|skip\w*|stop\w*|revers\w*|reconsider\w*|"
    r"on hold|paused?|void|nix\w*|turns? out|turned out|new plan|back to|revis\w*|correct\w*|amend\w*|overrid\w*|sold out|"
    r"out of stock|broke[n]?|unavailable|closed|retired|rolled? back|back to|back on|rain ?check|sorry|last day|quit|left|gave up|never|"
    r"no access|not till|til|until|extended|after all|anymore|any more|from now|new rate|went up|went down|failed)", re.I)
OPEN_CUE = re.compile(r"^\W*(actually|correction|scratch that|never ?mind|forget (that|it)|ignore (that|the)|disregard|update:|wait|oops|edit:|strike that|change of plan)", re.I)
POINTS_BACK = re.compile(r"\b(that|it|this|those|them|the above|same|previous|earlier|last one)\b", re.I)
DEAD_HEAD = re.compile(r"\b(cancel\w*|done|dropped|old|obsolete|archive\w*|outdated|void|not doing|scrapped|superseded|no longer|abandoned)\b", re.I)
DAYS = "monday tuesday wednesday thursday friday saturday sunday mon tue tues wed thu thur thurs fri sat sun today tomorrow tonight".split()
MONTHS = "january february march april june july august september october november december jan feb mar apr jun jul aug sep sept oct nov dec".split()
NUMWORD = dict(zip("zero one two three four five six seven eight nine ten eleven twelve".split(), map(str, range(13))))
# small groups where picking a different member contradicts
GROUPS = [set(g.split()) for g in (
    "cedar pine oak maple redwood composite bamboo steel aluminum vinyl plastic wood concrete brick tile laminate fir walnut birch copper brass",
    "red blue green white black gray grey yellow brown beige navy tan orange purple pink silver gold cream",
    "morning afternoon evening noon night midnight", "yes no", "open closed", "on off", "left right", "front back",
    "north south east west", "cash card check transfer", "indoor outdoor indoors outdoors inside outside", "weekly monthly daily yearly")]

def norm(line):
    """Spacing, bullet marks and a final full stop aren't changes."""
    s = " ".join(line.split())
    s = re.sub(r"^(?:[-*+•]|\d{1,2}[.)])\s+", "", s)
    return re.sub(r"(?<!\.)\.$", "", s).strip()
def stem(w):
    w = w.lower().replace("’", "'")
    if w.endswith("'s"): w = w[:-2]
    for suf, keep in (("ies", "y"), ("ing", ""), ("ed", ""), ("es", ""), ("s", "")):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            w = w[:-len(suf)] + keep; break
    if len(w) > 3 and w[-1] == w[-2] and w[-1] not in "aeiouls": w = w[:-1]
    if len(w) > 3 and w.endswith("e"): w = w[:-1]
    return w
def tokens(line):
    return re.findall(r"[a-z]+(?:'[a-z]+)?|\d+(?:[:.]\d+)?", line.lower().replace("’", "'"))
def content(line):
    return {stem(w) for w in tokens(line) if w not in STOP and len(w) > 1 and not w[0].isdigit()}
def values(line):
    """Typed values in a line: numbers by unit, days, months, group members."""
    out = {}
    t = [NUMWORD.get(w, w) if w != "one" else w for w in tokens(line)]
    for i, w in enumerate(t):
        if w[0].isdigit():
            unit = next((stem(x) for x in t[i + 1:i + 2] if x.isalpha() and x not in STOP), "")
            if unit in ("am", "pm") or ":" in w: unit = "time"
            if i and t[i - 1] == "at" and not unit: unit = "time"
            out.setdefault("num:" + unit, set()).add(w)
        elif w in DAYS: out.setdefault("day", set()).add(w[:3])
        elif w in MONTHS: out.setdefault("month", set()).add(w[:3])
        else:
            for k, g in enumerate(GROUPS):
                if w in g: out.setdefault(f"group{k}", set()).add(w)
    return out
def clash(a, b):
    va, vb = values(a), values(b)
    return any(k in vb and va[k].isdisjoint(vb[k]) for k in va)
def rows(files):
    """(file, line index, raw line, normalized, heading above)"""
    out = []
    for name in sorted(files):
        head = ""
        for i, raw in enumerate(str(files[name]).splitlines()):
            n = norm(raw)
            if not n: continue
            is_head = raw.lstrip().startswith("#") or (raw.rstrip().endswith(":") and len(n.split()) <= 5)
            out.append((name, i, raw, n, head))
            if is_head: head = n
    return out

def bears_on(claim_text, source, new, rare, near):
    """Does this new line correct, cancel or contradict the claim? near = it sits right after the source line."""
    base = content(source) | content(claim_text)
    shared = content(new) & base
    cue = bool(CUE.search(new))
    if OPEN_CUE.search(new) and (shared or near): return "correct"
    if near and cue and (POINTS_BACK.search(new) or shared): return "correct"
    if not shared: return None
    strong = shared & rare
    if cue and (strong or len(shared) >= 2): return "correct"
    if clash(source + " " + claim_text, new) and (len(shared) >= 2 or strong): return "contradict"
    # the same subject with a different number
    def amounts(x): return {w for w in tokens(re.sub(r"\b\d{1,2}/\d{1,2}\b", "", x)) if w[0].isdigit()}
    old_n, new_n = amounts(source + " " + claim_text), amounts(new)
    if strong and old_n and new_n and not (new_n & old_n): return "contradict"
    # nearly the same sentence with one thing swapped
    a, b = [stem(w) for w in tokens(source)], [stem(w) for w in tokens(new)]
    if len(shared) >= 2 and difflib.SequenceMatcher(None, a, b).ratio() >= 0.7: return "contradict"
    return None

class Claims:
    def __init__(self, state_dir):
        self.dir = str(state_dir); os.makedirs(self.dir, exist_ok=True)
        self.log = os.path.join(self.dir, "claims.log"); self.head = os.path.join(self.dir, "claims.head")
        self._load()
    # ---- the saved record: an append-only chain, never rewritten ----
    def _load(self):
        have_log, have_head = os.path.exists(self.log), os.path.exists(self.head)
        self.claims, self.chain, self.count = {}, "", 0
        if not have_log and not have_head: return
        if not have_log: raise ClaimsDamaged("The claim record is missing but its marker is still there.")
        try:
            with open(self.log, "rb") as f: data = f.read().decode("utf-8")
            if data and not data.endswith("\n"): raise ValueError("last entry is cut off")
            chains = [""]
            for text in data.split("\n")[:-1]:
                entry = json.loads(text)
                want = hashlib.sha256((self.chain + entry["body"]).encode()).hexdigest()
                if entry["sum"] != want: raise ValueError("an entry was altered")
                self.chain = want; chains.append(want); self.count += 1
                self._apply(json.loads(entry["body"]))
            if have_head:
                with open(self.head) as f: h = json.load(f)
                # one entry ahead means the process stopped between the two writes
                if not (self.count - 1 <= h["count"] <= self.count and chains[h["count"]] == h["chain"]):
                    raise ValueError("entries are missing")
            elif self.count > 1: raise ValueError("the marker file is missing")
        except ClaimsDamaged: raise
        except Exception as e:
            raise ClaimsDamaged(f"The claim record in this folder is damaged ({e}). Nothing was reset.") from None
    def _write(self, event):
        self._load()
        body = json.dumps(event, sort_keys=True)
        chain = hashlib.sha256((self.chain + body).encode()).hexdigest()
        with open(self.log, "a", encoding="utf-8") as f:
            f.write(json.dumps({"body": body, "sum": chain}) + "\n"); f.flush(); os.fsync(f.fileno())
        with open(self.head + ".tmp", "w") as f: json.dump({"count": self.count + 1, "chain": chain}, f)
        os.replace(self.head + ".tmp", self.head)
        self.chain = chain; self.count += 1; self._apply(event)
    def _apply(self, e):
        k = e["id"]
        if e["event"] == "add": self.claims[k] = {"history": [], "retired": False}
        c = self.claims[k]; c["history"].append(e)
        if e["event"] in ("add", "confirm"):
            if "text" in e: c["text"] = e["text"]
            c.update(file=e["file"], line=e["line"], seen=e["seen"], heading=e["heading"])
        if e["event"] == "retire": c["retired"] = True

    def _place(self, file, line, files):
        if file not in files: raise ValueError(f"There's no file called {file}.")
        n = norm(line)
        hit = next((r for r in rows(files) if r[0] == file and r[3] == n), None)
        if "\n" in line.strip() or not n or not hit: raise ValueError("That isn't one whole line of that file.")
        return {"file": file, "line": hit[2].strip(), "heading": hit[4], "seen": sorted({r[3] for r in rows(files)})}

    def add(self, claim_id, text, file, line, files):
        self._load()
        if claim_id in self.claims: raise ValueError(f"Claim {claim_id} already exists.")
        self._write(dict(event="add", id=claim_id, text=text, **self._place(file, line, files)))
    def confirm(self, claim_id, file, line, files):
        self._load()
        c = self.claims.get(claim_id)
        if not c or c["retired"]: raise ValueError(f"There's no open claim {claim_id}.")
        self._write(dict(event="confirm", id=claim_id, **self._place(file, line, files)))
    def retire(self, claim_id, why):
        self._load()
        if claim_id not in self.claims or self.claims[claim_id]["retired"]: raise ValueError(f"There's no open claim {claim_id}.")
        self._write({"event": "retire", "id": claim_id, "why": why})
    def history(self, claim_id):
        self._load()
        return [{k: v for k, v in e.items() if k != "seen"} for e in self.claims.get(claim_id, {}).get("history", [])]

    def check(self, files):
        self._load()
        now = rows(files)
        freq = {}
        for r in now:
            for w in content(r[3]): freq[w] = freq.get(w, 0) + 1
        rare = {w for w, n in freq.items() if n <= max(2, len(now) // 6)}
        out = []
        for cid, c in self.claims.items():
            if c["retired"]: continue
            out.append(self._one(cid, c, now, rare))
        return out

    def _one(self, cid, c, now, rare):
        source = norm(c["line"]); seen = set(c["seen"])
        new = [r for r in now if r[3] not in seen]
        same = [r for r in now if r[3] == source]
        res = lambda state, why, file, line: {"id": cid, "state": state, "why": why, "file": file, "old": c["line"], "new": line}
        if same:
            here = next((r for r in same if r[0] == c["file"]), same[0])
            near = {(here[0], r[1]) for r in [x for x in now if x[0] == here[0] and x[1] > here[1]][:1]}
            for r in new:
                how = bears_on(c["text"], source, r[3], rare, (r[0], r[1]) in near)
                if how:
                    word = "seems to correct or cancel" if how == "correct" else "seems to disagree with"
                    return res("recheck", f"A new line {word} this.", r[0], r[2].strip())
            heads = [r[4] for r in same]
            if all(DEAD_HEAD.search(h) for h in heads) and not DEAD_HEAD.search(c["heading"]):
                return res("recheck", "The line now sits under a heading that suggests it's been dropped.", here[0], here[4])
            return res("holds", "The line is still there and nothing new touches it.", here[0], None)
        # the source line isn't there any more: is something like it, or a correction of it?
        want = content(source); best, score = None, 0.0
        for r in new:
            got = content(r[3])
            overlap = len(want & got) / max(1, len(want))
            alike = difflib.SequenceMatcher(None, source.lower(), r[3].lower()).ratio()
            s = max(overlap, alike if (want & got) or alike >= 0.75 else 0)
            if s > score: best, score = r, s
        if best and score >= 0.5: return res("recheck", "The line this came from was reworded.", best[0], best[2].strip())
        for r in new:
            if bears_on(c["text"], source, r[3], rare, False) == "correct":
                return res("recheck", "The line is gone and a new one seems to replace it.", r[0], r[2].strip())
        return res("gone", "The line this came from was removed.", c["file"], None)
