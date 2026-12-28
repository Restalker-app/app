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
import focus_guard
def det():
    out = []
    def cb(h, _):
        q = wintypes.DWORD(0); u.GetWindowThreadProcessId(h, ctypes.byref(q)); b = ctypes.create_unicode_buffer(200); u.GetWindowTextW(h, b, 200); r = wintypes.RECT(); u.GetWindowRect(h, ctypes.byref(r))
        if u.IsWindowVisible(h) and b.value: out.append((q.value, b.value[:40], r.left, r.top, r.right - r.left, r.bottom - r.top, bool(u.GetWindowLongW(h, -20) & 8), h == u.GetForegroundWindow()))
        return True
    u.EnumWindows(ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)(cb), 0); return out
PIDS = lambda: next((p.pid for p in psutil.process_iter(["cmdline"]) if "--rk-store=alerts-setup" in " ".join(p.info["cmdline"] or []) and "--type=" not in " ".join(p.info["cmdline"] or [])), None)
orig = focus_guard.bring_forward
bat(); wait(st, 240); call(B + "/push/setup", True, 20)
for n in range(9):
    time.sleep(6); pid = PIDS(); print(f"-- {6 * (n + 1)} s, pid {pid}", *[d for d in det() if d[0] == pid or d[-1]], sep="\n  ", flush=True)
subprocess.Popen(["notepad.exe"]); time.sleep(4); print("notepad opened", order(), flush=True)
t0 = time.time(); print("press Show window", call(B + "/push/show", True, 20))
for n in range(8): time.sleep(2); print(f"   {time.time() - t0:.0f} s", order()[:8], flush=True)
print(*det()[:8], sep="\n  ", flush=True)
for n in range(3):
    np = subprocess.Popen(["notepad.exe"]); time.sleep(4); t0 = time.time(); r = orig(PIDS()); print("bring_forward itself ->", r, f"{time.time() - t0:.1f} s", order()[:8], flush=True)
print([l.strip()[:200] for l in open(os.path.join(F, "debug.log"), encoding="utf-8", errors="replace") if "[push]" in l][-8:])
# run 4
# 1798467826
# 1798468182
