"""Is it the blocker? The program's OWN alert manager against HotStock behind a blocker with the EasyPrivacy rules. usage: <folder> <zip>"""
import sys, os, time, json, zipfile, re, subprocess
F, Z = os.path.abspath(sys.argv[1]), sys.argv[2]
os.makedirs(F, exist_ok=True); zipfile.ZipFile(Z).extractall(F)
root = next(d for d, _, fs in os.walk(F) if "push_listener.py" in fs)
MODE = os.path.join(F, "mode.txt"); open(MODE, "w").write("off")
here = os.path.dirname(os.path.abspath(__file__))
px = subprocess.Popen([sys.executable, "-c", "from mitmproxy.tools.main import mitmdump; mitmdump()", "-p", "8899", "-s", os.path.join(here, "hs_block.py")], env={**os.environ, "RK_MODE": MODE})
time.sleep(8); os.chdir(root); sys.path.insert(0, root)
import push_listener as pl
T0 = time.time()
def say(*a): print(f"[{time.time()-T0:6.1f}]", *a, flush=True)
OLD = subprocess.Popen
class popen(OLD):
    def __init__(self, args, *a, **k):
        if isinstance(args, list) and any("--rk-store=alerts" in str(x) for x in args): args = args[:-1] + ["--proxy-server=127.0.0.1:8899", "--ignore-certificate-errors"] + args[-1:]
        super().__init__(args, *a, **k)
subprocess.Popen = popen
from playwright.sync_api import sync_playwright
hs = next(dict(t) for t in pl.BUILTIN if t["id"] == "hotstock")
for mode in ("off", "sync", "all"):
    open(MODE, "w").write(mode); pl.PROFILE = os.path.join(F, "prof_" + mode)
    m = pl.Manager(); m.trackers = [hs]; m._log = lambda s, mode=mode: say(mode, s[:1500]); m._push_trackers = lambda: [hs]
    try:
        m._connect(); r = m._enable_signup(hs)
        say(mode, "RESULT ok =", r["ok"], "|", r["note"]); ev = r["evidence"]
        say(mode, "console", ev["console"], "requests", [x for x in ev["requests"] if "onesignal" in x.lower()])
        pg = m._ctx.new_page(); pg.goto("https://www.hotstock.io/us"); pg.wait_for_timeout(3000); say(mode, "PROBE", m._page_probe(pg))
    except Exception as e: say(mode, "ERROR", str(e)[:400])
    m._disconnect(); m._kill_chrome_tree(m._proc); time.sleep(3)
px.kill()
