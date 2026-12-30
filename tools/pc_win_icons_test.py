"""v177: Restalker started again and again on a REAL Windows machine: does the icon of one of its working browsers ever stay on the taskbar?
usage: py tools/pc_win_icons_test.py <work folder> <update zip> [rounds]     (prints everything about a window whose icon stays)"""
import base64, io, json, os, shutil, subprocess, sys, time, urllib.request, zipfile, ctypes
from ctypes import wintypes
W = os.path.abspath(sys.argv[1]); shutil.rmtree(W, ignore_errors=True); os.makedirs(W)
subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "pc_starter.py"), os.path.abspath(sys.argv[2]), os.path.join(W, "n.zip")])
zipfile.ZipFile(os.path.join(W, "n.zip")).extractall(W); F = os.path.join(W, "Restalker"); sys.path.insert(0, F); os.chdir(F); B = "http://127.0.0.1:8001"
import psutil, taskbar, focus_guard
import uiautomation as auto
def call(u, post=False, t=5):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, data=b"" if post else None, method="POST" if post else "GET"), timeout=t) as r: return json.loads(r.read().decode("utf-8", "replace"))
    except Exception: return None
def wait(fn, s):
    t = time.time()
    while time.time() - t < s:
        v = fn()
        if v: return v
        time.sleep(1)
def bar():
    out = []
    try:
        for c, d in auto.WalkControl(auto.PaneControl(searchDepth=1, ClassName="Shell_TrayWnd"), maxDepth=12):
            if c.ControlTypeName == "ButtonControl" and (c.AutomationId or "").startswith("Appid:"): out.append((c.Name, c.AutomationId[7:]))
    except Exception as e: out.append(("bar unreadable " + repr(e)[:80], ""))
    return out
w32 = taskbar._Win()
BAD = lambda b: [x for x in b if ("chrome" in x[1].lower() or "firefox" in x[1].lower() or "camoufox" in x[1].lower() or "ms-playwright" in x[1].lower() or "Nightly" in x[0] or "Testing" in x[0]) and x[1] not in ("Chrome", "MSEdge", "Restalker.PC")]
u = ctypes.windll.user32
def tell():
    for h, pid, off in w32.windows():
        try: p = psutil.Process(pid); n = p.name(); c = " ".join(p.cmdline())
        except Exception as e: n, c = "?", repr(e)[:60]
        if not any(k in n.lower() for k in ("chrome", "firefox", "edge", "camou", "nightly")): continue
        r = wintypes.RECT(); u.GetWindowRect(h, ctypes.byref(r))
        ex = u.GetWindowLongW(h, -20) & 0xFFFFFFFF
        print("      window", h, repr(w32.title(h)[:50]), w32.cls(h), "| process", pid, n, "| place", (r.left, r.top, r.right, r.bottom), "off", off, "ours", w32.ours(pid), "iconic", bool(u.IsIconic(h)), f"ex {ex:#x} | {c[:90]} ... {c[-260:]}", flush=True)
def shot(name):
    try:
        from PIL import ImageGrab
        im = ImageGrab.grab(); b = io.BytesIO(); im.convert("RGB").save(b, "JPEG", quality=45); print("=== SHOT", name, base64.b64encode(b.getvalue()).decode(), flush=True)
    except Exception as e: print("no picture", e)
st = lambda: call(B + "/api/status")
N = int(sys.argv[3]) if len(sys.argv) > 3 else 6; good = 0
for i in range(N):
    subprocess.Popen(["cmd", "/c", "start_app.bat"], cwd=F, creationflags=0x10); s = wait(st, 240); t0 = time.time(); left = {}
    if i == 0:      # (one product with a cap: the buying browsers start too)
        call(B + "/api/newproducts?look=1"); time.sleep(4)
        for url, body in (("/api/matrix/addlist", {"newest": True}),):
            try: urllib.request.urlopen(urllib.request.Request(B + url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}), timeout=40).read()
            except Exception as e: print("add", e)
        ps = (call(B + "/api/matrix", t=30) or {}).get("products") or []
        if ps: urllib.request.urlopen(urllib.request.Request(B + "/api/matrix/cap", data=json.dumps({"key": ps[0]["key"], "cap": 95}).encode(), headers={"Content-Type": "application/json"}), timeout=40).read()
    told = False
    while time.time() - t0 < 100:
        for x in BAD(bar()): left.setdefault(x, []).append(round(time.time() - t0))
        if not told and any(len(v) >= 8 for v in left.values()): told = True; print("   an icon stays:", left, flush=True); tell(); shot(f"r{i}")
        time.sleep(1)
    box = [w32.title(h) for h, p_, o_ in w32.windows() if w32.cls(h) == "#32770" and w32.ours(p_)]; eng = ((call(B + "/api/buyer", t=20) or call(B + "/api/status") or {}).get("engine") or {}); log_ = [l.strip()[25:200] for l in open("debug.log", encoding="utf-8", errors="replace") if "[browsers]" in l or "could not start for buying" in l or "is ready to buy" in l][-7:]
    now = BAD(bar()); ok = not now and not told and not box; print("   boxes", box, "| its log:", *log_, sep="\n      ", flush=True); good += ok
    print("PASS" if ok else "FAIL", "round", i, "version", s and s.get("version"), "| now", now, "| seen", {k: (len(v), v[:3], v[-1]) for k, v in left.items()}, flush=True)
    if not ok:
        try: print("   program:", [str(l)[:200] for l in ((st() or {}).get("logs") or []) if "taskbar" in str(l)][-4:], [l.strip()[:200] for l in open("debug.log", encoding="utf-8", errors="replace") if "[taskbar]" in l][-5:], flush=True)
        except Exception as e: print(e)
        tell()
    call(B + "/api/quit", True); wait(lambda: not st(), 40); time.sleep(12)
print(f"ICONS SUMMARY {good} of {N}")
