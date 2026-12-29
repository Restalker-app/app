"""What the taskbar of a real Windows shows for Restalker's windows, and what changes it (nothing of Restalker runs here)."""
import ctypes, glob, http.server, json, os, struct, subprocess, sys, threading, time, urllib.request, zlib
from ctypes import wintypes
import comtypes, comtypes.client, psutil
from comtypes import GUID, COMMETHOD, IUnknown, HRESULT
import uiautomation as ua
W = os.path.abspath(sys.argv[1]); os.makedirs(W, exist_ok=True)
u = ctypes.windll.user32; sh = ctypes.windll.shell32
try: ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception: pass
comtypes.CoInitialize()
def P(*a): print(*a, flush=True)

# ---- the taskbar as a person sees it
def bar():
    out = []
    try:
        root = ua.ControlFromHandle(u.FindWindowW("Shell_TrayWnd", None))
        def walk(c, d):
            if d > 9: return
            for x in c.GetChildren():
                try:
                    if x.ClassName in ("Taskbar.TaskListButtonAutomationPeer", "MSTaskListWClass") or (x.ControlTypeName == "ButtonControl" and "Appid" in (x.AutomationId or "")):
                        out.append((x.Name, (x.AutomationId or "").replace("Appid: ", "")))
                        if x.ClassName != "MSTaskListWClass": continue
                except Exception: pass
                walk(x, d + 1)
        walk(root, 0)
    except Exception as e: out.append(("bar unreadable", repr(e)[:120]))
    return out
def show_bar(t): b = bar(); P(f"  bar [{t}]:", *[f"\n      {n!r}  <{i}>" for n, i in b]); return b

class ITaskbarList(IUnknown):
    _iid_ = GUID("{56FDF342-FD6D-11d0-958A-006097C9A090}")
    _methods_ = [COMMETHOD([], HRESULT, "HrInit"), COMMETHOD([], HRESULT, "AddTab", (["in"], wintypes.HWND, "h")), COMMETHOD([], HRESULT, "DeleteTab", (["in"], wintypes.HWND, "h")),
                 COMMETHOD([], HRESULT, "ActivateTab", (["in"], wintypes.HWND, "h")), COMMETHOD([], HRESULT, "SetActiveAlt", (["in"], wintypes.HWND, "h"))]
TB = comtypes.client.CreateObject(GUID("{56FDF344-FD6D-11d0-958A-006097C9A090}"), interface=ITaskbarList); TB.HrInit()

class PKEY(ctypes.Structure): _fields_ = [("fmtid", GUID), ("pid", wintypes.DWORD)]
class PV(ctypes.Structure): _fields_ = [("vt", ctypes.c_ushort), ("r1", ctypes.c_ushort), ("r2", ctypes.c_ushort), ("r3", ctypes.c_ushort), ("p", ctypes.c_void_p), ("p2", ctypes.c_void_p)]
class IPropertyStore(IUnknown):
    _iid_ = GUID("{886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99}")
    _methods_ = [COMMETHOD([], HRESULT, "GetCount", (["out"], ctypes.POINTER(wintypes.DWORD), "n")), COMMETHOD([], HRESULT, "GetAt", (["in"], wintypes.DWORD, "i"), (["out"], ctypes.POINTER(PKEY), "k")),
                 COMMETHOD([], HRESULT, "GetValue", (["in"], ctypes.POINTER(PKEY), "k"), (["in"], ctypes.POINTER(PV), "v")), COMMETHOD([], HRESULT, "SetValue", (["in"], ctypes.POINTER(PKEY), "k"), (["in"], ctypes.POINTER(PV), "v")),
                 COMMETHOD([], HRESULT, "Commit")]
FMT = GUID("{9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3}")      # AppUserModel: 2 relaunch command, 3 relaunch icon, 4 relaunch name, 5 ID
def store(h):
    p = ctypes.POINTER(IPropertyStore)(); sh.SHGetPropertyStoreForWindow.argtypes = [wintypes.HWND, ctypes.POINTER(GUID), ctypes.c_void_p]
    r = sh.SHGetPropertyStoreForWindow(h, ctypes.byref(IPropertyStore._iid_), ctypes.byref(p)); return p if r == 0 else None
def props(h):
    s = store(h); o = {}
    for pid, n in ((5, "id"), (2, "cmd"), (3, "icon"), (4, "name")):
        v = PV()
        try: s.GetValue(ctypes.byref(PKEY(FMT, pid)), ctypes.byref(v)); o[n] = ctypes.wstring_at(v.p) if v.vt == 31 and v.p else None
        except Exception as e: o[n] = repr(e)[:80]
    return o
def dress(h, **kw):
    s = store(h)
    for pid, n in ((2, "cmd"), (4, "name"), (3, "icon"), (5, "id")):
        if n in kw:
            b = ctypes.create_unicode_buffer(kw[n]); v = PV(vt=31, p=ctypes.cast(b, ctypes.c_void_p)); s.SetValue(ctypes.byref(PKEY(FMT, pid)), ctypes.byref(v))
    s.Commit()

def wins(root=None, title=None):
    out = []; pids = None
    if root: 
        try: pids = {root} | {c.pid for c in psutil.Process(root).children(recursive=True)}
        except Exception: pids = {root}
    def cb(h, _):
        pid = wintypes.DWORD(0); u.GetWindowThreadProcessId(h, ctypes.byref(pid)); b = ctypes.create_unicode_buffer(300); u.GetWindowTextW(h, b, 300)
        if u.IsWindowVisible(h) and b.value and (pids is None or pid.value in pids) and (title is None or title in b.value):
            r = wintypes.RECT(); u.GetWindowRect(h, ctypes.byref(r)); out.append((h, b.value[:60], (r.left, r.top, r.right - r.left, r.bottom - r.top)))
        return True
    u.EnumWindows(ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)(cb), 0); return out

# ---- a page that stands for Restalker's
def png(sz=64):
    raw = b"".join(b"\0" + bytes((20, 40, 80, 255)) * sz for _ in range(sz))
    c = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    return b"\x89PNG\r\n\x1a\n" + c(b"IHDR", struct.pack(">IIBBBBB", sz, sz, 8, 6, 0, 0, 0)) + c(b"IDAT", zlib.compress(raw)) + c(b"IEND", b"")
PAGE = ['page_old.html']; HITS = []
class H(http.server.BaseHTTPRequestHandler):
    def do_POST(s): HITS.append((time.time(), 'closed')); s.send_response(200); s.send_header('Content-Length', '0'); s.end_headers()
    def do_GET(s):
        if s.path.startswith('/poll'): HITS.append((time.time(), 'own' if 'own=1' in s.path else 'tab')); s.send_response(200); s.send_header('Content-Length', '0'); s.end_headers(); return
        ico = s.path.endswith(".png"); b = png() if ico else open(os.path.join(os.path.dirname(os.path.abspath(__file__)), PAGE[0]), "rb").read()
        s.send_response(200); s.send_header("Content-Type", "image/png" if ico else "text/html"); s.send_header("Content-Length", str(len(b))); s.end_headers(); s.wfile.write(b)
    def log_message(s, *a): pass
threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1", 8001), H).serve_forever, daemon=True).start()
ico = os.path.join(W, "restalker.ico"); p = png(); open(ico, "wb").write(struct.pack("<HHH", 0, 1, 1) + struct.pack("<BBBBHHII", 64, 64, 0, 0, 1, 32, len(p), 22) + p)


C = r"C:\Program Files\Google\Chrome\Application\chrome.exe"; NF = ["--no-first-run", "--no-default-browser-check"]
live = lambda s=3: (lambda t: sorted({k for a, k in HITS if a > t}))((time.sleep(s), time.time() - s + .3)[1])
def links():
    import comtypes.client as cc
    ws = cc.CreateObject("WScript.Shell", dynamic=True); o = []
    for l in glob.glob(os.path.expandvars(r"%APPDATA%\Microsoft\Internet Explorer\Quick Launch\User Pinned\TaskBar\*.lnk")) + glob.glob(os.path.expandvars(r"%APPDATA%\Microsoft\Internet Explorer\Quick Launch\User Pinned\ImplicitAppShortcuts\*\*.lnk")):
        try: s = ws.CreateShortcut(l); o.append((os.path.basename(l), s.TargetPath, s.Arguments, s.IconLocation))
        except Exception as e: o.append((l, repr(e)[:80]))
    return o
def buttons(ident):
    res = []
    def walk(c, d):
        if d > 9: return
        for x in c.GetChildren():
            try:
                if x.ClassName == "Taskbar.TaskListButtonAutomationPeer" and ident in x.AutomationId: res.append(x)
            except Exception: pass
            walk(x, d + 1)
    walk(ua.ControlFromHandle(u.FindWindowW("Shell_TrayWnd", None)), 0); return res
def pin(ident):
    b = buttons(ident)
    if not b: return "no button"
    b[0].RightClick(simulateMove=False); time.sleep(3)
    def seek(c, d=0):
        if d > 7: return None
        for y in c.GetChildren():
            if "pin to taskbar" in (y.Name or "").lower() and "unpin" not in y.Name.lower(): return y
            z = seek(y, d + 1)
            if z: return z
    for c in ua.GetRootControl().GetChildren():
        if c.ClassName in ("Shell_TrayWnd", "Progman", "WorkerW"): continue
        it = seek(c)
        if it: it.Click(simulateMove=False); time.sleep(4); return "pinned"
    return "no menu line"
rw = lambda: [w for w in wins() if w[1].startswith("Restalker")]
for page in ("page_old.html", "page_new.html"):
    PAGE[0] = page; HITS.clear(); P("=====", page)
    subprocess.Popen([C] + NF + ["--new-window", "--start-maximized", "http://localhost:8001/"]); time.sleep(8); P(" only the tab:", live(), rw())
    subprocess.Popen(f'cmd /c start "" "{C}" --app=http://localhost:8001/'); time.sleep(8); P(" own window opened -> who is live:", live(), rw())
    app = lambda: [w for w in rw() if "Google Chrome" not in w[1]]; tab = lambda: [w for w in rw() if "Google Chrome" in w[1]]
    if page == "page_old.html": P(" pin it, as v175 is:", pin("Chrome.localhost")); P("   pins:", *["\n     " + repr(x) for x in links()]); show_bar("pinned")
    t = tab(); u.keybd_event(0x12, 0, 0, 0); u.ShowWindow(t[0][0], 3); u.SetForegroundWindow(t[0][0]); u.keybd_event(0x12, 0, 2, 0); time.sleep(6)
    P(" the old tab only LOOKED at (it covers the own window) -> who is live:", live(), rw())
    a = app()
    if a: HITS.clear(); u.PostMessageW(a[0][0], 0x10, 0, 0); time.sleep(5); P(" the own window closed with X -> the page said so:", any(k == "closed" for _, k in HITS), "| still live:", live(), rw())
    show_bar("after that")
    if page == "page_old.html":
        b = buttons("Chrome.localhost"); before = len(wins())
        if b: b[0].Click(simulateMove=False); time.sleep(6); P(" the pinned icon pressed:", [w for w in wins()][:8], live())
    for w in wins():
        if "Google Chrome" in w[1] or w[1].startswith(("Restalker", "New Tab")): u.PostMessageW(w[0], 0x10, 0, 0)
    time.sleep(5)
# the black window: its icon away, and back when it has something to say
for how in ("conhost.exe cmd /c", "cmd /c"):
    subprocess.Popen(f'{how} "title Restalker black window & ping -n 60 127.0.0.1 >nul"', creationflags=0x10); time.sleep(4)
    b = [w for w in wins() if "Restalker black" in w[1]]; h = b[0][0]; c = ctypes.create_unicode_buffer(99); u.GetClassNameW(h, c, 99)
    P("==", how, c.value); u.ShowWindow(h, 7); time.sleep(1); show_bar("minimized"); TB.DeleteTab(h); time.sleep(2); show_bar("icon away"); TB.AddTab(h); u.ShowWindow(h, 9); time.sleep(2); show_bar("and back"); u.PostMessageW(h, 0x10, 0, 0); time.sleep(3)
P("END")
