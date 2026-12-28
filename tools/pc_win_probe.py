"""Finds causes on a REAL Windows machine (nothing is published): the tracker sign-in window, the renamed browser, the page's tab, the button after Close."""
import ctypes, importlib.util, json, os, shutil, subprocess, sys, time, urllib.request, zipfile
from ctypes import wintypes
W = os.path.abspath(sys.argv[1]); shutil.rmtree(W, ignore_errors=True); os.makedirs(W)
HERE = os.path.dirname(os.path.abspath(__file__))
subprocess.run([sys.executable, os.path.join(HERE, "pc_starter.py"), os.path.abspath(sys.argv[2]), os.path.join(W, "n.zip")])
zipfile.ZipFile(os.path.join(W, "n.zip")).extractall(W); F = os.path.join(W, "Restalker"); B = "http://127.0.0.1:8001"
import psutil
u = ctypes.windll.user32
def P(*a): print(*a, flush=True)
def call(url, post=False, t=6, body=b""):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=body if post else None, method="POST" if post else "GET", headers={"Content-Type": "application/json"}), timeout=t) as r: return json.loads(r.read().decode("utf-8", "replace"))
    except Exception as e: return {"_err": str(e)[:80]}
def wins(only=("chrome.exe", "msedge.exe")):
    out = []
    def cb(h, _):
        pid = wintypes.DWORD(0); u.GetWindowThreadProcessId(h, ctypes.byref(pid))
        if u.IsWindowVisible(h):
            b = ctypes.create_unicode_buffer(200); u.GetWindowTextW(h, b, 200)
            try: n = psutil.Process(pid.value).name().lower()
            except Exception: n = "?"
            if b.value and n in only:
                r = wintypes.RECT(); u.GetWindowRect(h, ctypes.byref(r)); out.append((n, b.value[:70], r.left, r.top, h == u.GetForegroundWindow()))
        return True
    u.EnumWindows(ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)(cb), 0); return out
def shot(n):
    try:
        from PIL import ImageGrab; os.makedirs("shots", exist_ok=True); ImageGrab.grab().save(f"shots/{n}.png")
    except Exception as e: P("no picture", e)
subprocess.Popen(["cmd", "/c", "start_app.bat"], cwd=F, creationflags=0x00000010)
t = time.time()
while time.time() - t < 240 and "_err" in call(B + "/api/status"): time.sleep(2)
P("A program up after", round(time.time() - t), "s", (call(B + "/api/status") or {}).get("version")); time.sleep(5)
def setup(tag):
    P(tag, "press ->", call(B + "/push/setup", True)); t = time.time()
    for s in (3, 8, 15, 30, 60, 100):
        while time.time() - t < s: time.sleep(.5)
        p = ((call(B + "/api/status") or {}).get("push") or {})
        P(tag, f"{s} s:", wins(), "| setup_open", p.get("setup_open"), "| err", str(p.get("last_error"))[:90])
    shot(tag)
setup("B1-idle")
P("start ->", str(call(B + "/api/start", True))[:200]); time.sleep(90)
P("B2 before pressing (watching): setup window still there?", wins()); setup("B2-watching")
P("log:", *[x for x in open(os.path.join(F, "debug.log"), encoding="utf-8", errors="replace").read().splitlines() if "push" in x][-25:], sep="\n   ")
# C the page's own window
exe = next(x for x in (r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe") if os.path.exists(x))
from playwright.sync_api import sync_playwright
for kind, arg in (("tab", B), ("own window", "--app=" + B)):
    prof = os.path.join(W, "prof_" + kind[:3]); pr = subprocess.Popen([exe, "--remote-debugging-port=9555", "--user-data-dir=" + prof, "--no-first-run", "--no-default-browser-check", arg]); time.sleep(6)
    with sync_playwright() as pw:
        b = pw.chromium.connect_over_cdp("http://127.0.0.1:9555"); pg = [x for x in b.contexts[0].pages if "8001" in x.url][0]
        pg.goto(B + "/browsers"); pg.goto(B + "/"); n = pg.evaluate("history.length")
        try: pg.evaluate("setTimeout(()=>window.close(),50)")
        except Exception: pass
        time.sleep(2); P("C", kind, "| pages visited", n, "| window.close() closed it:", pg.is_closed(), "| titles", [x[1] for x in wins()])
        try: b.close()
        except Exception: pass
    # the helper's way: the window is asked to close, as its X does
    hit = 0
    def cb(h, _):
        global hit
        bu = ctypes.create_unicode_buffer(200); u.GetWindowTextW(h, bu, 200); pid = wintypes.DWORD(0); u.GetWindowThreadProcessId(h, ctypes.byref(pid))
        if u.IsWindowVisible(h) and pid.value == pr.pid and "restalker" in bu.value.lower(): u.PostMessageW(h, 0x0010, 0, 0); hit += 1
        return True
    u.EnumWindows(ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)(cb), 0); time.sleep(3)
    P("C", kind, "| closed from outside:", hit, "| process ended:", pr.poll() is not None); subprocess.run(["taskkill", "/F", "/T", "/PID", str(pr.pid)], capture_output=True)
# D the renamed browser
P("D install", subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "camoufox"], capture_output=True, text=True).returncode, subprocess.run([sys.executable, "-m", "camoufox", "fetch"], capture_output=True, text=True, timeout=600).stdout[-160:])
code = '''import importlib.util,sys,time,psutil
def load(p):
    s=importlib.util.spec_from_file_location("cm",p); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
cm=load(sys.argv[1]); from playwright.sync_api import sync_playwright; from camoufox.sync_api import NewBrowser
pw=sync_playwright().start(); b=cm.launch_marked("amazon",lambda: NewBrowser(pw,headless=True,os="windows")); b.new_page().goto("https://example.com"); time.sleep(3)
me=psutil.Process(); r=cm.census(psutil,me)
print("names",sorted({p.name() for p in me.children(recursive=True)}),"| parts (MB)",{k:round(v) for k,v in r["parts"].items()},"| closed for memory:",cm.ff_kill("amazon"),flush=True)
import os; os._exit(0)'''
open(os.path.join(W, "d.py"), "w").write(code)
for n, p in (("v174", os.path.join(F, "cpu_monitor.py")), ("with the fix", os.path.join(HERE, "probe_cpu_monitor.py"))):
    r = subprocess.run([sys.executable, os.path.join(W, "d.py"), p], capture_output=True, text=True, timeout=240, cwd=F); P("D", n, r.stdout[-400:], r.stderr[-300:] if r.returncode else "")
# E Close, then Start again six minutes later
k = call(B + "/api/keeper"); P("E helper", {x: k.get(x) for x in ("port",)}); h = lambda w, post=False: call(f"http://127.0.0.1:{k['port']}/{w}?w={k['word']}", post)
P("E close", h("close", True)); time.sleep(40); P("E after 40 s", h("state")); time.sleep(300); P("E after 6 min: state", h("state"), "| Start again ->", h("again", True))
