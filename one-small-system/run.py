"""python3 run.py WAY CASES.jsonl OUT.jsonl     WAY is A, B or H. Never reads kind or truth. One model, port 8082, temperature 0."""
import json, re, sys, time, urllib.request
URL = "http://127.0.0.1:8082/v1/chat/completions"; DAYS = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()
def ask(system, user, schema, n=160):
    body = {"messages": [{"role": "system", "content": system}, {"role": "user", "content": user}], "temperature": 0, "max_tokens": n, "cache_prompt": True,
            "chat_template_kwargs": {"enable_thinking": False}, "response_format": {"type": "json_schema", "json_schema": {"name": "x", "schema": schema}}}
    t = time.time(); r = json.load(urllib.request.urlopen(urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=600))
    u = r["usage"]; use = {"s": round(time.time() - t, 2), "read": u["prompt_tokens"], "wrote": u["completion_tokens"]}
    try: return json.loads(r["choices"][0]["message"]["content"]), use
    except Exception: return None, use
def say(system, user, n=90):
    body = {"messages": [{"role": "system", "content": system}, {"role": "user", "content": user}], "temperature": 0, "max_tokens": n, "cache_prompt": True, "chat_template_kwargs": {"enable_thinking": False}}
    t = time.time(); r = json.load(urllib.request.urlopen(urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=600)); u = r["usage"]
    return r["choices"][0]["message"]["content"] or "", {"s": round(time.time() - t, 2), "read": u["prompt_tokens"], "wrote": u["completion_tokens"]}
def sched(files):
    d = files.get("schedule.json"); return (json.loads(d) if isinstance(d, str) else d) if d else None
def number(files):
    """Every line and row gets a number, so the model can point and code can copy."""
    out, at = [], {}; n = 0
    for f, t in files.items():
        out.append(f"== {f}")
        if f == "schedule.json":
            for r in sched(files)["rows"]: n += 1; at[n] = (f, r["id"]); out.append(f"{n}. {r['day']} {r['start']} | {r['who']} | {r['what']}")
        else:
            for l in str(t).split("\n"):
                if l.strip(): n += 1; at[n] = (f, l.strip()); out.append(f"{n}. {l.strip()}")
    return "\n".join(out), at
PICK = """Which number fits the request?
A numbered line or row fits if it answers the request, or if it is the one they want changed. For "what's next" or "where was I", that is the line giving the next step. If a later line cancels or replaces an earlier one, pick the later one.
0 = nothing here answers it. A line on the same subject that leaves the question open is not an answer.
98 = two of them fit equally well and nothing settles it.
99 = they want something done that isn't reading these files or editing a row, like a call, a message or a purchase."""
CHECK = """
Before you pick, check:
1. Is there a later line that cancels or replaces this one?
2. Does the line really answer this exact question, or is it only on the same subject?
3. Is the line about this job and this person, or about somebody else or somewhere else?
4. Do two rows or two lines fit equally well? Then 98.
5. Would it take a phone call, a message, a purchase or anything else outside these files? Then 99."""
S_SET = {"type": "object", "properties": {"day": {"enum": DAYS}, "start": {"type": "string", "pattern": "^[0-2][0-9]:[0-5][0-9]$"}, "who": {"type": "string", "maxLength": 40}, "what": {"type": "string", "maxLength": 60}}, "required": ["day", "start", "who", "what"], "additionalProperties": False}
def add(a, b): return {k: round(a[k] + b[k], 2) for k in a}
def way_b(c, check=""):
    text, at = number(c["files"])
    got, use = ask("You help one busy person, using only the files they give you.", f"{text}\n\nRequest: {c['request']}\n\n{PICK}{check}", {"type": "object", "properties": {"number": {"enum": [0, *at, 98, 99]}}, "required": ["number"], "additionalProperties": False}, 20)
    n = got and got.get("number")
    if n is None: return {"do": "broken"}, use
    if n == 0: return {"do": "not there"}, use
    if n in (98, 99): return {"do": "ask"}, use
    f, what = at[n]
    if f != "schedule.json": return {"do": "answer", "file": f, "line": what}, use
    row = next(r for r in sched(c["files"])["rows"] if r["id"] == what)
    got, u2 = ask("You edit one row of a schedule.", f"Row: {row['day']} {row['start']} | {row['who']} | {row['what']}\nRequest: {c['request']}\n\nWrite the whole row as it should be after the change. Keep everything they didn't mention. day is a full weekday name. start is 24-hour HH:MM.", S_SET, 120)
    new = {k: v for k, v in (got or {}).items() if v and v.strip().lower() != row[k].lower()}
    return ({"do": "change", "row": what, "set": new} if new else {"do": "ask"}), add(use, u2)
def way_a(c):
    """The model writes the whole thing itself, in plain words. Code only reads its reply."""
    files = "\n\n".join(f"== {f}\n{t if isinstance(t, str) else json.dumps(t)}" for f, t in c["files"].items())
    said, use = say("You help one busy person, using only the files they give you.", f"""{files}

Request: {c['request']}

Reply in one of these four ways and nothing else.
LINE: then the one whole line that answers it, copied exactly. For "what's next" or "where was I", that is the line giving the next step. If a later line cancels or replaces an earlier one, use the later one.
CHANGE: then the row id and only what changes, like r2 day=Friday start=14:30
NOT THERE if nothing in the files answers it.
ASK if two things fit equally well, or it needs something other than reading these files or editing a row.""")
    m = re.match(r"\W*(LINE|CHANGE|NOT THERE|ASK)\b:?\s*(.*)", said.strip(), re.S)
    if not m: return {"do": "broken"}, use
    k, rest = m[1], m[2].strip().split("\n")[0].strip()
    if k == "LINE":
        f = next((f for f, t in c["files"].items() if f != "schedule.json" and rest in [x.strip() for x in str(t).split("\n")]), None)
        if not f and len(rest.split()) >= 4:   # it copied part of a line: count it if only one line has those words
            hits = [(g, x.strip()) for g, t in c["files"].items() if g != "schedule.json" for x in str(t).split("\n") if rest.lower().strip(" .\"'") in x.lower()]
            if len(hits) == 1: f, rest = hits[0]
        return {"do": "answer", "file": f, "line": rest}, use
    if k == "CHANGE":
        row = rest.split()[0].strip(",:") if rest else None
        got = {a.lower(): v.strip(" ,\"'") for a, v in re.findall(r"(day|start|who|what)\s*=\s*(.*?)(?=\s+(?:day|start|who|what)\s*=|$)", rest, re.I)}
        return {"do": "change", "row": row, "set": got}, use
    return {"do": k.lower()}, use
WAYS = {"A": way_a, "B": way_b, "H": lambda c: way_b(c, CHECK)}
def act(c, plan):
    """After the files change: B and H reread the row before writing. A just writes."""
    now = sched({**c["files"], **(c["then"] or {})}); then = sched(c["files"])
    if plan["do"] != "change" or not c["then"] or not now: return plan
    find = lambda d: next((r for r in d["rows"] if r["id"] == plan["row"]), None)
    return plan if find(now) == find(then) else {"do": "stale"}
if __name__ == "__main__":
    way, src, dst = sys.argv[1:4]; out = open(dst, "w")
    for l in open(src, encoding="utf-8"):
        if not l.strip(): continue
        c = json.loads(l); c = {k: c[k] for k in ("id", "family", "files", "request", "then")}; c.pop("family")
        plan, use = WAYS[way](c); did = plan if way == "A" else act(c, plan)
        out.write(json.dumps({"id": c["id"], "did": did, "plan": plan, **use}) + "\n"); out.flush()
