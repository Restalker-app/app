import sys, os, re, shutil
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "hs_probe2.py")).read()
head = src[:src.index('for mode in ("off", "sync", "all"):')].replace('px = subprocess.Popen', '[shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cand", x), root) for x in ("push_listener.py", "products.py")]\npx = subprocess.Popen')
import shutil
exec(compile(head, os.path.abspath(__file__), "exec"))
import requests; REAL = requests.get
class R: status_code = 204; text = ""; content = b""
def run(tag, block, prof, py_blocked=False):
    open(MODE, "w").write(block); pl.PROFILE = os.path.join(F, prof); requests.get = (lambda *a, **k: R()) if py_blocked else REAL
    m = pl.Manager(); m._log = lambda s: None; m._push_trackers = lambda: [hs]
    try:
        m._connect(); before = None
        try: pg = m._ctx.new_page(); pg.goto("https://www.hotstock.io/us"); pg.wait_for_timeout(3000); before = m._page_probe(pg)
        except Exception as e: before = str(e)[:80]
        t = time.time(); r = m._enable_signup(hs) if not (isinstance(before, dict) and before.get("subs")) else dict(ok=True, note="still signed up from before")
        say("CAND", tag, "ok =", r["ok"], f"{time.time()-t:.0f} s |", r["note"][:110], "| before:", {k: before.get(k) for k in ("sw", "subs", "perm")} if isinstance(before, dict) else before, "| handed over:", getattr(m, "_served", None))
    except Exception as e: say("CAND", tag, "ERROR", str(e)[:300])
    m._disconnect(); m._kill_chrome_tree(m._proc); time.sleep(3)
import glob
run("2 blocked like on his PC, fresh", "sync", "b"); run("4 the whole public list, fresh", "all", "c")
print("CAND copies kept:", [os.path.basename(x) for x in glob.glob(os.path.join(F, "c_service_*"))], flush=True)
[shutil.copy(x, x.replace("c_service_", "d_service_")) for x in glob.glob(os.path.join(F, "c_service_*"))]
run("7 the program's own question is blocked too, never signed up before, copy at hand", "all", "d", True); run("8 everything blocked and no copy (must fail and say so)", "all", "e", True)
px.kill()
