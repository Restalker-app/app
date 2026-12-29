"""v175 on a REAL Windows machine: Restalker's own window (opens, Close closes it and nothing else, Start again makes no second one),
Start again long after Close, the tracker sign-in window pressed while the program starts, product photos by number, the renamed browser.
usage: py tools/pc_win_v175_test.py <work folder> <update zip>"""
import ctypes, json, os, shutil, subprocess, sys, time, urllib.request, zipfile
from ctypes import wintypes
W = os.path.abspath(sys.argv[1]); shutil.rmtree(W, ignore_errors=True); os.makedirs(W)
HERE = os.path.dirname(os.path.abspath(__file__))
subprocess.run([sys.executable, os.path.join(HERE, "pc_starter.py"), os.path.abspath(sys.argv[2]), os.path.join(W, "n.zip")])
zipfile.ZipFile(os.path.join(W, "n.zip")).extractall(W); F = os.path.join(W, "Restalker"); B = "http://127.0.0.1:8001"
import psutil
sys.path.insert(0, F); import keeper
u = ctypes.windll.user32; N = [0, 0]
def ok(n, c, more=""):
    N[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + n + "  | " + str(more)[:400], flush=True); return c
def call(url, post=False, t=6):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=b"" if post else None, method="POST" if post else "GET"), timeout=t) as r: return json.loads(r.read().decode("utf-8", "replace"))
    except Exception: return None
def wait(fn, s, step=.5):
    t = time.time()
    while time.time() - t < s:
        v = fn()
        if v: return v
        time.sleep(step)
def wins():
    out = []
    def cb(h, _):
        pid = wintypes.DWORD(0); u.GetWindowThreadProcessId(h, ctypes.byref(pid))
        if u.IsWindowVisible(h):
            b = ctypes.create_unicode_buffer(200); u.GetWindowTextW(h, b, 200)
            try: p = psutil.Process(pid.value); n = p.name().lower(); c = " ".join(p.cmdline())
            except Exception: n = c = ""
            if b.value and n in ("chrome.exe", "msedge.exe"): out.append((n, b.value[:80], "alerts-setup" in c, h == u.GetForegroundWindow()))
        return True
    u.EnumWindows(ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)(cb), 0); return out
def order():
    """the windows from the front to the back: True = the sign-in window, None = Notepad, False = any other"""
    out = []
    def cb(h, _):
        pid = wintypes.DWORD(0); u.GetWindowThreadProcessId(h, ctypes.byref(pid)); b = ctypes.create_unicode_buffer(200); u.GetWindowTextW(h, b, 200)
        if u.IsWindowVisible(h) and b.value:
            try: c = " ".join(psutil.Process(pid.value).cmdline())
            except Exception: c = ""
            out.append(True if "alerts-setup" in c else None if "Notepad" in b.value else False)
        return True
    u.EnumWindows(ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)(cb), 0); return out
def bat(): subprocess.Popen(["cmd", "/c", "start_app.bat"], cwd=F, creationflags=0x00000010)
def helper():
    k = wait(lambda: (lambda d: d if d and d.get("port") else None)(call(B + "/api/keeper")), 60)
    return lambda what, post=False, own=False: call(f"http://127.0.0.1:{k['port']}/{what}?w={k['word']}" + ("&own=1" if own else ""), post)
st = lambda: call(B + "/api/status")
exe = next(x for x in (r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe") if os.path.exists(x))
subprocess.Popen([exe, "--no-first-run", "--no-default-browser-check", "--new-window", "https://example.com"]); time.sleep(8)
print("the PC's ordinary browser:", subprocess.run('reg query "HKCU\\Software\\Microsoft\\Windows\\Shell\\Associations\\UrlAssociations\\http\\UserChoice" /v ProgId', shell=True, capture_output=True, text=True).stdout.strip()[-60:], "| windows:", wins(), flush=True)
other = lambda: any("Example" in w[1] for w in wins())
bat(); s = wait(st, 240); ok("1 the program is up", s, s and s.get("version"))
# the sign-in window, pressed at once - while the watching is just beginning
pressed = call(B + "/push/setup", True, 20); seen = []; FRONT = []
for sec in (5, 12, 20, 35, 50, 70, 90):
    t0 = time.time(); wait(lambda: False, 0.1)
    while time.time() - t0 < (sec - (seen[-1][0] if seen else 0)): time.sleep(.5)
    o_ = order(); FRONT += [sec] if o_ and o_[0] is True else []
    p = ((wait(st, 20) or {}).get("push") or {}); seen.append((sec, bool(p.get("setup_open")), [(w[1], w[3]) for w in wins() if w[2]], (st() or {}).get("running")))
print("   sign-in window over time:", *seen, sep="\n     ", flush=True)
ok("2 the sign-in window, pressed at the start, comes and STAYS while the watching runs", pressed and all(x[1] and x[2] for x in seen[2:]) and any(x[3] for x in seen), pressed)
front0 = bool(FRONT); subprocess.Popen(["notepad.exe"]); time.sleep(3)
call(B + "/push/show", True, 20); ok("3 it stands in front at the start, and again when Show window is pressed", front0 and wait(lambda: (lambda o: o.index(True) < o.index(None) if True in o and None in o else False)(order()), 15), (front0, order()))
call(B + "/push/probe", True, 20); ok("4 Done closes it", wait(lambda: not [w for w in wins() if w[2]], 40)); ok("5 and the listening takes over", wait(lambda: ((st() or {}).get("push") or {}).get("connected"), 150))
# a tracker's own link ("an easy route to open the trackers"): its page in the window that holds the sign-in; a second tracker joins it as a
# tab; closing the window with its X brings the listening back by itself
sw = lambda: [w for w in wins() if w[2]]
r = call(B + "/push/open?t=hotstock", True, 20); a = wait(lambda: [w for w in sw() if "stock" in w[1].lower() or "settings" in w[1].lower()], 45)
ok("5b a tracker's name pressed: HotStock opens in its own window", r and r.get("ok") and a, (r, sw(), ((st() or {}).get("push") or {}).get("setup_for")))
r = call(B + "/push/open?t=trackalacker", True, 20); b = wait(lambda: [w for w in sw() if "lacker" in w[1].lower() or "moment" in w[1].lower() or "attention" in w[1].lower()], 45)
ok("5c a second one joins the same window", r and r.get("ok") and b and len(sw()) == 1, sw())
def shut():
    def cb(h, _):
        pid = wintypes.DWORD(0); u.GetWindowThreadProcessId(h, ctypes.byref(pid))
        try: c = " ".join(psutil.Process(pid.value).cmdline())
        except Exception: c = ""
        if u.IsWindowVisible(h) and "alerts-setup" in c: u.PostMessageW(h, 0x0010, 0, 0)
        return True
    u.EnumWindows(ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)(cb), 0)
shut(); ok("5d the window closed with its X: gone, and the alerts are heard again by themselves", wait(lambda: not sw(), 30) and wait(lambda: ((st() or {}).get("push") or {}).get("connected") and not ((st() or {}).get("push") or {}).get("setup_open"), 150))
own = keeper.own_windows
ok("6 Restalker's page stands in a window of its own", wait(own, 60), (own(), wins()))
for i in range(3):
    h = helper(); boot = (st() or {}).get("boot"); t = time.time()
    h("again", True, True); up = wait(lambda: (st() or {}).get("boot") not in (None, boot), 200); time.sleep(20)
    ok(f"7.{i} Start again in the own window: the new copy answers, still ONE window", up and len(own()) == 1, (f"{time.time() - t - 20:.0f} s", own()))
    h = helper(); t = time.time(); h("close", True, True); gone = wait(lambda: (h("state") or {}).get("state") == "closed" and not own(), 60)
    ok(f"8.{i} Close: the program AND its window are gone, your other browser window is still there", gone and st() is None and other(), (f"{time.time() - t:.0f} s", own(), other()))
    if i == 0:                                   # a page in an ordinary tab still shows "Start again": it asks every 20 s - then the button is pressed 6.5 minutes later
        end = time.time() + 390
        while time.time() < end: h("state"); time.sleep(20)
        time.sleep(1); r = h("again", True); ok("9 Start again 6.5 minutes after Close works", r and wait(st, 200), r)
    else:
        time.sleep(3); bat(); wait(st, 240)
    ok(f"10.{i} opened again: its own window again", wait(own, 60), own())
    time.sleep(12)
h = helper(); h("close", True, True); wait(lambda: (h("state") or {}).get("state") == "closed", 60); time.sleep(3)
import lifeline
real = lifeline._own_window_browser; lifeline._own_window_browser = lambda: exe          # (Chrome, whatever this machine's default is)
import threading, http.server
class Pg(http.server.BaseHTTPRequestHandler):
    def do_GET(self): self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers(); self.wfile.write(b"<title>Restalker v175</title>x")
    def log_message(self, *a): pass
sv = http.server.ThreadingHTTPServer(("127.0.0.1", 8123), Pg); threading.Thread(target=sv.serve_forever, daemon=True).start()
lifeline.open_own_window("http://localhost:8123"); cw = wait(own, 30); names = [w for w in wins() if w[1].startswith("Restalker")]
own(close=True); time.sleep(3); ok("10c the same with Chrome as the PC's browser: a window of its own beside your open Chrome, closed alone", cw and names and names[0][0] == "chrome.exe" and not own() and other(), (cw, names, own(), other()))
lifeline._own_window_browser = real
print(open(os.path.join(F, "restalker_restart.log"), encoding="utf-8", errors="replace").read()[-3500:], flush=True)
# ---- photos by number (the real picture servers of the stores)
code = r'''
import sys, os, json; sys.path.insert(0, os.getcwd()); os.environ["RK_TEST_NOEXIT"] = "1"
import matrix, thumbs
cat = json.load(open(sys.argv[1], encoding="utf-8")); matrix.take_central_bb(cat); good = tot = 0
for p in cat["products"]:
    links = [("bestbuy" if "bestbuy" in x["u"] else "x", x["u"]) for x in (p.get("sx") or []) if x.get("u")] + ([("amazon", "https://www.amazon.com/dp/" + p["a"])] if p.get("a") else [])
    bb = [l for l in links if l[0] == "bestbuy"]
    if not bb and "auctis" not in json.dumps(p): continue
    tot += 1; k = "t%d|%s" % (tot, "bundle" if "undle" in p.get("n", "") else "box" if "ox" in p.get("n", "") else "pack"); hits = []
    for store, url in thumbs.direct_pictures(links):
        try:
            img, ct, _ = thumbs._get(url, thumbs.MAX_IMG); hits.append((store, len(img), bool(len(img) >= 2500 and thumbs._big_enough(img) and thumbs.shape_fits(k.partition("|")[2], img))))
        except Exception as e: hits.append((store, str(e)[:50], False))
    good += any(x[2] for x in hits); print("   ", p.get("n", "")[:70], hits, flush=True)
print("PHOTOS", good, "of", tot)
'''
open(os.path.join(W, "p.py"), "w").write(code)
r = subprocess.run([sys.executable, os.path.join(W, "p.py"), os.path.join(HERE, "..", "mobile", "catalog.json")], cwd=F, capture_output=True, text=True, timeout=400); print(r.stdout[-6000:], r.stderr[-600:], flush=True)
# ---- the renamed browser, as it is installed today
code = r'''
import importlib.util, sys, time, psutil, os
s = importlib.util.spec_from_file_location("cm", sys.argv[1]); cm = importlib.util.module_from_spec(s); s.loader.exec_module(cm)
from playwright.sync_api import sync_playwright; from camoufox.sync_api import NewBrowser
pw = sync_playwright().start(); b = cm.launch_marked("amazon", lambda: NewBrowser(pw, headless=True, os="windows")); b.new_page().goto("https://example.com"); time.sleep(3)
me = psutil.Process(); r = cm.census(psutil, me)
print("names", sorted({p.name() for p in me.children(recursive=True)}), "| MB", {k: round(v) for k, v in r["parts"].items()}, "| closed for memory:", cm.ff_kill("amazon"), flush=True); os._exit(0)
'''
open(os.path.join(W, "d.py"), "w").write(code)
for v in ("-3.12", "-3.11", "-3.13"):
    if subprocess.run(["py", v, "-c", "1"], capture_output=True).returncode: continue
    try:
        subprocess.run(["py", v, "-m", "pip", "install", "-q", "camoufox", "psutil", "playwright"], capture_output=True, timeout=400); subprocess.run(["py", v, "-m", "camoufox", "fetch"], capture_output=True, timeout=600)
        r = subprocess.run(["py", v, os.path.join(W, "d.py"), os.path.join(F, "cpu_monitor.py")], capture_output=True, text=True, timeout=240, cwd=W)
    except Exception as e: print("renamed browser, Python", v, e, flush=True); continue
    print("renamed browser, Python", v, r.stdout[-500:], r.stderr[-300:] if r.returncode else "", flush=True)
    if "names" in r.stdout: ok("11 the stealth browser is counted and can be closed for memory, whatever its name", "'amazon'" in r.stdout and "closed for memory: 0" not in r.stdout, r.stdout[-300:]); break
print(f"V175 SUMMARY {N[0]} passed, {N[1]} failed", flush=True)
