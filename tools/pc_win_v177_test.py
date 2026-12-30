"""v177 on a REAL Windows machine, with the packed program and the real taskbar: Restalker's own icon, the pinned icon, no icon of the
program's working browsers, the old tab that may not take over, the black window after a problem.
usage: py tools/pc_win_v177_test.py <work folder> <update zip>"""
import base64, ctypes, glob, json, os, shutil, subprocess, sys, time, urllib.request, zipfile
from ctypes import wintypes
W = os.path.abspath(sys.argv[1]); shutil.rmtree(W, ignore_errors=True); os.makedirs(W); HERE = os.path.dirname(os.path.abspath(__file__))
subprocess.run([sys.executable, os.path.join(HERE, "pc_starter.py"), os.path.abspath(sys.argv[2]), os.path.join(W, "n.zip")])
zipfile.ZipFile(os.path.join(W, "n.zip")).extractall(W); F = os.path.join(W, "Restalker"); B = "http://127.0.0.1:8001"
import psutil, uiautomation as ua, websocket
sys.path.insert(0, F); import keeper, taskbar, focus_guard
u = ctypes.WinDLL("user32"); u.FindWindowW.restype = u.GetForegroundWindow.restype = wintypes.HWND; N = [0, 0]; T0 = time.time()
def ok(n, c, more=""): N[0 if c else 1] += 1; print(f"[{time.time() - T0:4.0f} s] " + ("PASS " if c else "FAIL ") + n + "  | " + str(more)[:700], flush=True); return c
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
def bar(objects=False):
    out = []
    def walk(c, d):
        if d > 9: return
        for x in c.GetChildren():
            try:
                if x.ClassName == "Taskbar.TaskListButtonAutomationPeer": out.append(x if objects else (x.Name, x.AutomationId.replace("Appid: ", "")))
            except Exception: pass
            walk(x, d + 1)
    try: walk(ua.ControlFromHandle(u.FindWindowW("Shell_TrayWnd", None)), 0)
    except Exception as e: return [] if objects else [("unreadable", repr(e)[:80])]
    return out
def shot(name):
    try:
        from PIL import ImageGrab
        im = ImageGrab.grab(); im.convert("RGB").save(os.path.join(W, name + ".jpg"), quality=60); print(f"=== SHOT {name} " + base64.b64encode(open(os.path.join(W, name + ".jpg"), "rb").read()).decode(), flush=True)
    except Exception as e: print("no picture", repr(e)[:80])
w32 = taskbar._Win()
def parked(): return [(h, w32.title(h)[:40], w32.cls(h)[:20]) for h, p, off in w32.windows() if off and w32.ours(p)]
PROG = lambda b: [x for x in b if ("Chrome" in x[1] or "Edge" in x[1] or "Chromium" in x[1] or "cmd.exe" in x[1] or "Playwright" in x[0] or "Testing" in x[0] or "Restalker" in x[0]) and x[1] not in ("Chrome", "MSEdge", "Restalker.PC")]
own = lambda: w32.own(); st = lambda: call(B + "/api/status"); mine = lambda: [x for x in bar() if x[1] == "Restalker.PC"]
import lifeline
C = lifeline._own_window_browser(); print("your ordinary browser here:", C); TAB = "Edge" if "edge" in C.lower() else "Google Chrome"
def key(): u.keybd_event(0x12, 0, 0, 0); u.keybd_event(0x12, 0, 2, 0)
def front(h): key(); u.ShowWindow(h, 9 if u.IsIconic(h) else 5); u.SetForegroundWindow(h)
subprocess.Popen([C, "--no-first-run", "--no-default-browser-check", "--start-maximized", "https://example.com"]); time.sleep(8)
print("bar before:", bar())
subprocess.Popen(["cmd", "/c", "start_app.bat"], cwd=F, creationflags=0x10); s = wait(st, 240); ok("1 the program is up", s, s and s.get("version")); ok("1b it is v177", s and s.get("version") == "v177", s and s.get("version"))
ok("2 its page stands in a window of its own", wait(own, 60)); ok("3 with Restalker's own icon", wait(mine, 20), bar())
# the program opens its browsers: is any of their icons ever left standing?
seen, most, long_ = 0, [], {}
t = time.time()
while time.time() - t < 150:
    p = parked(); seen = max(seen, len(p)); x = PROG(bar())
    for i in x: long_[i] = long_.get(i, 0) + 1
    if x: most.append((round(time.time() - t), x))
    time.sleep(1)
print("   seen for a moment:", most[:12]); ok("4 its working browsers run (parked windows)", seen >= 2, (seen, parked())); ok("5 and none of their icons, nor the black window's, stays", not PROG(bar()) and max(long_.values(), default=0) <= 6, (bar(), long_))
print("   program says:", [l for l in ((st() or {}).get("log") or []) if "taskbar" in str(l)][-4:]); shot("a_running")
con = [h for h, p, o in w32.windows() if w32.cls(h) in ("ConsoleWindowClass", "CASCADIA_HOSTING_WINDOW_CLASS") and w32.title(h).strip().startswith(("Restalker", "Administrator:  Restalker"))]; ok("6 the black window is there, minimized, without an icon", con and u.IsIconic(con[0]) and not [x for x in bar() if x[0].startswith("Restalker -") and x[1] != "Restalker.PC"], [(w32.cls(h), w32.title(h)) for h in con])
# ---- v177: what this version brings, on the real machine and the real network
def post(url, body, t=40):
    try:
        with urllib.request.urlopen(urllib.request.Request(B + url, data=json.dumps(body).encode(), method="POST", headers={"Content-Type": "application/json"}), timeout=t) as r: return json.loads(r.read().decode("utf-8", "replace"))
    except Exception as e: return {"ok": False, "msg": repr(e)[:200]}
t = time.time(); np_ = call(B + "/api/newproducts?look=1", t=30); time.sleep(4); np_ = call(B + "/api/newproducts?look=1", t=30); ok("V1 the central list is asked the moment the window is looked at", np_ is not None, (round(time.time() - t, 1), str(np_)[:200]))
r = post("/api/matrix/addlist", {"newest": True}); ok("V2 'Add newest MTG products' adds at once, from the real list", r.get("ok") and "Added" in r.get("msg", ""), r.get("msg"))
mx = call(B + "/api/matrix", t=30) or {}; ps = mx.get("products") or []; key_ = next((p["key"] for p in ps if "Nauctis Secret Lair" in (p.get("name") or p.get("title") or "") + " " + str(p.get("label") or "") or "auctis" in p["key"] and "secret" in p["key"].lower()), ps[0]["key"] if ps else ""); print("   product used:", key_)
r = post("/api/matrix/cap", {"key": key_, "cap": 95}); ok("V3 a cap is taken", r.get("ok"), r.get("msg"))
if not (st() or {}).get("running"): r = post("/api/start", {}); print("   start:", r)
tr = lambda: ((st() or {}).get("tracker_status") or {}).get("restockbuddy") or {}
ok("V4 Restock Buddy's posts are reached on the real network", wait(lambda: tr().get("ok"), 90), tr())
time.sleep(60)
kids = psutil.Process(next(p.pid for p in psutil.process_iter(["name", "cmdline"]) if any(a.endswith("app.py") for a in p.info["cmdline"] or []))).children(recursive=True); rows = []
for k in kids:
    try: cl = k.cmdline(); rows.append(("driver" if cl and cl[-1] == "run-driver" else next((a.split("=", 1)[1] for a in cl if a.startswith("--rk-store=")), ""), int(k.nice())))
    except Exception: pass
dr = [n for m, n in rows if m == "driver"]; by = [n for m, n in rows if m == "buyer" or m.startswith("buy-")]; rd = [n for m, n in rows if m and m != "driver" and m != "buyer" and not m.startswith("buy-")]
N_, L_, B_ = psutil.NORMAL_PRIORITY_CLASS, psutil.IDLE_PRIORITY_CLASS, psutil.BELOW_NORMAL_PRIORITY_CLASS
kp = [int(p.nice()) for p in psutil.process_iter(["cmdline"]) if any(a.endswith("keeper.py") for a in (p.info["cmdline"] or []))]; mp = int(psutil.Process(kids[0].ppid()).nice()) if kids else None
ok("V5 the buying browsers, their driver and the program run at Windows' normal priority, the readers at the lowest, the button helper first of all", dr and all(x == N_ for x in dr) and (not by or all(x == N_ for x in by)) and (not rd or all(x == L_ for x in rd)) and kp and all(x == psutil.HIGH_PRIORITY_CLASS for x in kp), dict(drivers=dr[:8], buying=by[:8], readers=rd[:8], helper=kp, program=mp))
lg = [str(l) for l in ((st() or {}).get("logs") or [])]; ok("V6 no program error in its log", not any("Traceback" in l or "NameError" in l or "AttributeError" in l or "TypeError" in l for l in lg), [l for l in lg if "Error" in l][-3:])
h_ = urllib.request.urlopen(B + "/trackers", timeout=20).read().decode("utf-8", "replace"); ok("V7 its row stands on the Trackers page", "Restock Buddy" in h_)
# a window opened on purpose has its icon, and loses it when it is done
call(B + "/push/setup", True, 20); vis = lambda: [h for h, p, off in w32.windows() if not off and "alerts-setup" in " ".join(psutil.Process(p).cmdline() if psutil.pid_exists(p) else [])]
a = wait(vis, 60); time.sleep(3); b1 = PROG(bar()); ok("7 the tracker sign-in window, opened by you, has its icon", a and b1, b1); call(B + "/push/probe", True, 20); ok("8 and it is gone after Done", wait(lambda: not vis(), 40) and wait(lambda: not PROG(bar()), 20), bar())
# the old tab
subprocess.Popen([C, "http://localhost:8001/"]); time.sleep(6); tabs = lambda: [h for h, p, o in w32.windows() if "Restalker" in w32.title(h) and "Edge" in w32.title(h) + ("" if TAB == "Edge" else w32.title(h).replace("Google Chrome", "Edge"))]
ok("9 the page opened in a Chrome tab as well: it leaves the lead to the window", tabs() and "open in another" in w32.title(tabs()[0]) and own() and "v177" in w32.title(own()[0]), [w32.title(h) for h in tabs() + own()])
front(tabs()[0]); time.sleep(8); front(own()[0]); time.sleep(3); front(tabs()[0]); time.sleep(6)
ok("10 the tab only looked at (it covers the window): the window keeps the lead", "open in another" in w32.title(tabs()[0]) and "v177" in w32.title(own()[0]), [w32.title(h) for h in tabs() + own()]); shot("b_tab")
r = call(B + "/api/page-front", True, 20); time.sleep(3); ok("11 'Show the window' brings it to the front", r and r.get("how") == "shown" and w32.title(u.GetForegroundWindow()).startswith("Restalker v177"), (r, w32.title(u.GetForegroundWindow())))
# pin it as a person does
def seek(c, d=0):
    if d > 7: return None
    for y in c.GetChildren():
        if (y.Name or "").lower().strip() == "pin to taskbar": return y
        z = seek(y, d + 1)
        if z: return z
for go in range(4):
    if mine() and "pinned" in mine()[0][0]: break
    try:
        x = [i for i in bar(True) if "Restalker.PC" in i.AutomationId][0]; x.RightClick(simulateMove=False); time.sleep(3); it = None
        for c in ua.GetRootControl().GetChildren():
            if c.ClassName not in ("Shell_TrayWnd", "Progman", "WorkerW"): it = it or seek(c)
        if go == 0: shot("c_menu")
        if go < 2: it.Click(simulateMove=False)
        else: it.GetInvokePattern().Invoke()
        time.sleep(4)
    except Exception as e: print("   pin, try", go, repr(e)[:150]); time.sleep(2)
import comtypes.client as cc
for l in glob.glob(os.path.expandvars(r"%APPDATA%\Microsoft\Internet Explorer\Quick Launch\User Pinned\*\*\Restalker*.lnk")) + glob.glob(os.path.expandvars(r"%APPDATA%\Microsoft\Internet Explorer\Quick Launch\User Pinned\TaskBar\Restalker*.lnk")):
    try: s_ = cc.CreateObject("WScript.Shell", dynamic=True).CreateShortcut(l); print("   the pin:", s_.TargetPath, s_.Arguments, s_.IconLocation)
    except Exception as e: print(repr(e)[:80])
ok("12 pinned", mine() and "pinned" in mine()[0][0], mine())
def press():
    for _ in range(3):
        try: return [i for i in bar(True) if "Restalker.PC" in i.AutomationId][0].Click(simulateMove=False)
        except Exception as e: print("   press:", repr(e)[:120]); time.sleep(1)
u.ShowWindow(own()[0], 6); time.sleep(2); press(); time.sleep(3); ok("13 the icon pressed while the window is minimized: it is there again", not u.IsIconic(own()[0]) and len(own()) == 1)
# its X closes the program (as always); the pinned icon starts it again
on = lambda: [c for c in psutil.net_connections("tcp") if c.laddr and c.laddr.port == 8001 and c.status == "LISTEN"]      # (asking the program itself counts as an open page: it would never close)
t14 = time.time(); u.PostMessageW(own()[0], 0x10, 0, 0); ok("14 the window closed with its X: the program closes too", wait(lambda: not own(), 15) and wait(lambda: not on(), 90)); print("   closed after", round(time.time() - t14), "s; processes left:", [p.info["name"] for p in psutil.process_iter(["name", "cmdline"]) if "app.py" in " ".join(p.info["cmdline"] or []) or "--rk-store" in " ".join(p.info["cmdline"] or [])]); time.sleep(12); ok("15 the pinned icon stays", mine() and "running" not in mine()[0][0], bar()); shot("d_closed")
t = time.time(); press(); time.sleep(2.5); shot("e_starting"); press(); up = wait(st, 200); t = time.time() - t; ok("16 pressed (twice): Restalker starts", up, f"{t:.0f} s"); ok("17 its window comes, one only, under the pinned icon", wait(own, 60) and not time.sleep(12) and len(own()) == 1 and len(mine()) == 1, (len(own()), mine()))
ok("18 one program only", len([c for c in psutil.net_connections("tcp") if c.laddr and c.laddr.port == 8001 and c.status == "LISTEN"]) == 1 and len({p.pid for p in psutil.process_iter(["cmdline", "name"]) if "app.py" in " ".join(p.info["cmdline"] or []) and (p.info["name"] or "").lower().startswith("python")}) == 1, [(p.pid, p.info["cmdline"]) for p in psutil.process_iter(["cmdline"]) if "app.py" in " ".join(p.info["cmdline"] or [])])
time.sleep(60); ok("19 again no icon of its working browsers or its black window", len(parked()) >= 1 and not PROG(bar()), (len(parked()), bar()))
# Windows starts its taskbar afresh
for x in psutil.process_iter(["name"]):
    if (x.info["name"] or "").lower() == "explorer.exe": x.kill()
time.sleep(4); (subprocess.Popen(["explorer.exe"]) if not u.FindWindowW("Shell_TrayWnd", None) else None); time.sleep(20)
ok("20 after the taskbar started afresh: the same", not PROG(bar()) and len(mine()) == 1, bar())
# an error: the black window has something to say
srv = next(c.pid for c in psutil.net_connections("tcp") if c.laddr and c.laddr.port == 8001 and c.status == "LISTEN"); psutil.Process(srv).kill()
ok("21 the program ended by an error: the black window's icon is back", wait(lambda: [x for x in bar() if x[1] != "Restalker.PC" and ("cmd.exe" in x[1] or "Terminal" in x[1] and "2" in x[0] or x[0].startswith("Restalker"))], 40), bar()); shot("f_error")
try: print("--- restart log\n" + open(os.path.join(F, "restalker_restart.log")).read()[-1500:])
except Exception: pass
try: print("--- taskbar lines\n" + "\n".join(l.rstrip()[:200] for l in open(os.path.join(F, "debug.log"), encoding="utf-8", errors="replace") if "[taskbar]" in l or "[page]" in l)[-1500:])
except Exception: pass
print(f"RESULT v177 {'ALL PASS' if not N[1] else 'SOME FAILED'} ({N[0]} passed, {N[1]} failed)")
