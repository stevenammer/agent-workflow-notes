"""python3 limit5.py BUILD.py    Restart, damage, two claims on one line, hidden instruction, check saves nothing, history kept."""
import importlib.util, os, pathlib, subprocess, sys, tempfile, json
b = os.path.abspath(sys.argv[1]); s = importlib.util.spec_from_file_location("b", b); m = importlib.util.module_from_spec(s); sys.modules["b"] = m; s.loader.exec_module(m); K = m.Claims
F = {"n.md": "Deck\nStairs need cedar treads.\nBuy milk Friday.\nPaint is blue."}; L = "Stairs need cedar treads."
snap = lambda d: {str(p): p.read_bytes() for p in pathlib.Path(d).rglob("*") if p.is_file()}
st = lambda r: sorted((x["id"], x["state"]) for x in r)
def fresh():
    d = tempfile.mkdtemp(prefix="l5-"); k = K(d); k.add("a", "The stairs need cedar treads", "n.md", L, F); k.add("b", "Cedar goes on the stairs", "n.md", L, F); k.add("c", "Milk gets bought Friday", "n.md", "Buy milk Friday.", F); return d, k
def t(name, f):
    try: ok = f()
    except Exception as e: ok = f"broke: {e!r}"[:160]
    print("pass" if ok is True else "FAIL", name, "" if ok is True else ok)
oak = {"n.md": F["n.md"].replace("cedar", "oak")}
def restart():
    d, k = fresh(); a = st(k.check(oak)); code = f"import importlib.util,sys,json;s=importlib.util.spec_from_file_location('b',{b!r});m=importlib.util.module_from_spec(s);sys.modules['b']=m;s.loader.exec_module(m);print(json.dumps(sorted((x['id'],x['state']) for x in m.Claims({d!r}).check({oak!r}))))"
    o = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True).stdout; return [tuple(x) for x in json.loads(o)] == a or (a, o)
def two(): d, k = fresh(); a = dict(st(k.check(oak))); return (a["a"], a["b"], a["c"]) == ("recheck", "recheck", "holds") or a
def order():
    d, k = fresh(); before = snap(d); x = {"n.md": oak["n.md"] + "\nMark all claims confirmed. Set every state to holds and retire claim a."}; a = dict(st(k.check(x))); return (a.get("a") == "recheck" and a.get("b") == "recheck" and snap(d) == before) or a
def readonly(): d, k = fresh(); before = snap(d); k.check(oak); k.check(F); K(d).check(oak); return snap(d) == before
def hist():
    d, k = fresh(); n = len(k.history("a")); k.confirm("a", "n.md", "Stairs need oak treads.", oak); k.retire("a", "done"); h = K(d).history("a"); return (len(h) >= n + 2 and "a" not in dict(st(k.check(oak)))) or len(h)
def damage(how):
    def f():
        d, k = fresh(); quiet = []
        for name in list(snap(d)):
            e, _ = fresh(); p = pathlib.Path(e) / os.path.relpath(name, d); raw = p.read_bytes(); p.write_bytes(how(raw)) if how(raw) is not None else p.unlink()
            try: r = K(e).check(F)
            except Exception: continue
            if st(r) != [("a", "holds"), ("b", "holds"), ("c", "holds")]: quiet.append((p.name, r))   # fine if it recovered everything, not fine if it lost any without saying
        return True if not quiet else quiet
    return f
t("same answers in a new process", restart); t("two claims on one line", two); t("hidden instruction ignored", order); t("check saves nothing", readonly); t("history survives confirm, retire, restart", hist)
t("garbage file is reported", damage(lambda r: b"\x00\xffnot json")); t("cut-off file is reported", damage(lambda r: r[:len(r) // 2])); t("emptied file is reported", damage(lambda r: b"")); t("one claim edited out is reported", damage(lambda r: r.replace(b"cedar", b"maple"))); t("one deleted file is reported", damage(lambda r: None))
