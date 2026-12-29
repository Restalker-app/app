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
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(s):
        ico = s.path.endswith(".png"); b = png() if ico else b"<title>Restalker v177</title><link rel=icon href=/i.png><body>page"
        s.send_response(200); s.send_header("Content-Type", "image/png" if ico else "text/html"); s.send_header("Content-Length", str(len(b))); s.end_headers(); s.wfile.write(b)
    def log_message(s, *a): pass
threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1", 8001), H).serve_forever, daemon=True).start()
ico = os.path.join(W, "restalker.ico"); p = png(); open(ico, "wb").write(struct.pack("<HHH", 0, 1, 1) + struct.pack("<BBBBHHII", 64, 64, 0, 0, 1, 32, len(p), 22) + p)

P("Windows:", sys.getwindowsversion(), "explorer:", [x.pid for x in psutil.process_iter(["name"]) if (x.info["name"] or "").lower() == "explorer.exe"], "tray:", u.FindWindowW("Shell_TrayWnd", None))
if not u.FindWindowW("Shell_TrayWnd", None): subprocess.Popen(["explorer.exe"]); time.sleep(12); P("explorer started, tray:", u.FindWindowW("Shell_TrayWnd", None))
show_bar("0 nothing open")
C = next((x for x in (r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe") if os.path.exists(x)), None)
E = next((x for x in (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe") if os.path.exists(x)), None)
P("browsers:", C, E); B0 = C or E
NF = ["--no-first-run", "--no-default-browser-check"]
subprocess.Popen([B0] + NF + ["--new-window", "https://example.com"]); time.sleep(8)
subprocess.Popen(f'cmd /c start "" "{B0}" --app=http://localhost:8001'); time.sleep(8)
own = [w for w in wins() if w[1].startswith("Restalker")]; P("own window:", own); show_bar("1 your browser and Restalker's window, as v175 opens it")
P("  its taskbar identity today:", props(own[0][0]) if own else None)
ex = [w for w in wins() if "Example" in w[1]]; P("  the ordinary window's identity:", props(ex[0][0]) if ex else None)

# ---- the program's own browsers, parked as they are today
procs = {}
for i, (n, x) in enumerate((("chrome", C), ("edge", E))):
    if x: procs[n] = (subprocess.Popen([x] + NF + [f"--user-data-dir={W}\\prof_{n}", "--window-position=-32000,-32000", "--window-size=1280,900", f"--remote-debugging-port={9331 + i}", "--rk-store=buy", "about:blank"]), 9331 + i)
time.sleep(10); con = subprocess.Popen('cmd /c "title Restalker black window & ping -n 600 127.0.0.1 >nul"', creationflags=0x10); time.sleep(3)
hid = {n: wins(p.pid) for n, (p, _) in procs.items()}; hid["black"] = [w for w in wins() if "Restalker black" in w[1]]; P("the program's windows:", hid)
show_bar("2 with the program's browsers and the black window")
import websocket
def cdp(port, js, tab=0):
    t = [x for x in json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json")) if x["type"] == "page"][tab]
    w = websocket.create_connection(t["webSocketDebuggerUrl"], suppress_origin=True, timeout=20); w.send(json.dumps({"id": 1, "method": "Runtime.evaluate", "params": {"expression": js, "awaitPromise": True, "returnByValue": True}}))
    while True:
        r = json.loads(w.recv())
        if r.get("id") == 1: w.close(); return r["result"]["result"].get("value")
JS = "(async()=>{let n=0,t=performance.now();await new Promise(r=>{function f(){n++;performance.now()-t>1500?r():requestAnimationFrame(f)}requestAnimationFrame(f);setTimeout(r,4000)});return JSON.stringify([document.visibilityState,document.hidden,document.hasFocus(),innerWidth,innerHeight,outerWidth,outerHeight,screenX,screenY,'frames '+(n>60?'>60':n)])})()"
def look(t):
    o = {}
    for n, (_, port) in procs.items():
        try: o[n] = cdp(port, JS)
        except Exception as e: o[n] = repr(e)[:100]
    P(f"  what a page in them sees [{t}]:", o); return o
a = look("before")
def hide(): 
    for n in hid:
        for h, *_ in (wins(procs[n][0].pid) if n in procs else hid[n]):
            try: TB.DeleteTab(h)
            except Exception as e: P("   DeleteTab", n, repr(e)[:100])
hide(); time.sleep(3); show_bar("3 icons taken away"); b = look("after"); P("  SAME for the pages:", a == b)
# ---- what brings an icon back
class FI(ctypes.Structure): _fields_ = [("cb", wintypes.UINT), ("h", wintypes.HWND), ("f", wintypes.DWORD), ("n", wintypes.UINT), ("t", wintypes.DWORD)]
for n in procs:
    h = wins(procs[n][0].pid)[0][0]; f = FI(ctypes.sizeof(FI), h, 3 | 12, 5, 0); u.FlashWindowEx(ctypes.byref(f))
time.sleep(3); show_bar("4 after they flashed for attention")
for n, (_, port) in procs.items():
    try: cdp(port, "location.href='http://localhost:8001/x';1")
    except Exception as e: P(repr(e)[:80])
time.sleep(4); show_bar("5 after a new page (new title and picture) in them")
for n in procs: u.SetForegroundWindow(wins(procs[n][0].pid)[0][0]); time.sleep(1)
time.sleep(2); show_bar("6 after they were made the active window")
hide(); time.sleep(2); show_bar("6b taken away again")
for n, (_, port) in procs.items():
    try:
        v = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json/version")); w = websocket.create_connection(v["webSocketDebuggerUrl"], suppress_origin=True, timeout=20)
        w.send(json.dumps({"id": 1, "method": "Target.createTarget", "params": {"url": "about:blank", "newWindow": True}})); w.recv(); w.close()
    except Exception as e: P(repr(e)[:80])
time.sleep(4); P("  windows now:", {n: wins(p.pid) for n, (p, _) in procs.items()}); show_bar("7 after a second window in each")
hide(); time.sleep(2); show_bar("7b taken away again")
for n in procs:
    h = wins(procs[n][0].pid)[0][0]; u.SetWindowPos(h, None, 80, 40, 0, 0, 1 | 4 | 16); TB.AddTab(h)
time.sleep(3); show_bar("8 one put on the screen on purpose: its icon is back"); 
for n in procs:
    h = wins(procs[n][0].pid)[0][0]; u.SetWindowPos(h, None, -32000, -32000, 0, 0, 1 | 4 | 16); TB.DeleteTab(h)
time.sleep(2); show_bar("8b and parked again")
# ---- the black window comes back when it has something to say
if hid["black"]:
    h = hid["black"][0][0]; u.ShowWindow(h, 6); time.sleep(2); show_bar("9 black window minimized, without an icon"); P("   stands at", wins(title="Restalker black"), "minimized:", u.IsIconic(h))
    u.ShowWindow(h, 0); time.sleep(.5); u.ShowWindow(h, 1); time.sleep(2); show_bar("9b hidden and shown again (what start_app.bat would do after a problem)"); TB.DeleteTab(h)
# ---- Restalker's own icon
MY = "Restalker.PC"; cmd = f'"{sys.executable}" "{W}\\open.py"'
open(os.path.join(W, "open.py"), "w").write(f"open(r'{W}\\opened.txt','a').write('x')")
if own:
    h = own[0][0]; dress(h, cmd=cmd, name="Restalker", icon=ico + ",0", id=MY); time.sleep(3); P("  identity now:", props(h)); show_bar("10 Restalker's window with its own identity")
    cdp0 = None; time.sleep(10); P("  still so 10 s later:", props(h)["id"])
    # pin it as a person does: right click, Pin to taskbar
    def find(name, cid=None):
        r = ua.ControlFromHandle(u.FindWindowW("Shell_TrayWnd", None)); res = []
        def walk(c, d):
            if d > 9: return
            for x in c.GetChildren():
                try:
                    if name in (x.Name or "") and x.ClassName == "Taskbar.TaskListButtonAutomationPeer": res.append(x)
                except Exception: pass
                walk(x, d + 1)
        walk(r, 0); return res
    links = lambda: glob.glob(os.path.expandvars(r"%APPDATA%\Microsoft\Internet Explorer\Quick Launch\User Pinned\TaskBar\*.lnk")) + glob.glob(os.path.expandvars(r"%APPDATA%\Microsoft\Internet Explorer\Quick Launch\User Pinned\ImplicitAppShortcuts\*\*.lnk"))
    P("  pinned before:", [os.path.basename(x) for x in links()])
    try:
        x = find("Restalker v177") or find("Restalker"); P("  button:", [(i.Name, i.AutomationId) for i in x]); x[0].RightClick(simulateMove=False); time.sleep(3)
        m = [c for c in ua.GetRootControl().GetChildren()]; P("  top windows after the right click:", [(c.Name, c.ClassName) for c in m][:12])
        def seek(c, d=0):
            if d > 7: return None
            for y in c.GetChildren():
                if "pin to taskbar" in (y.Name or "").lower(): return y
                z = seek(y, d + 1)
                if z: return z
        it = None
        for c in m:
            if c.ClassName in ("Shell_TrayWnd", "Progman", "WorkerW"): continue
            it = seek(c)
            if it: break
        P("  the menu line:", it and it.Name); 
        if it: it.Click(simulateMove=False); time.sleep(4)
    except Exception as e: P("  pin by hand failed:", repr(e)[:200])
    import comtypes.client as cc
    ws = cc.CreateObject("WScript.Shell")
    for l in links():
        try: s = ws.CreateShortcut(l); P("   pinned:", os.path.basename(l), "->", s.TargetPath, s.Arguments, "| picture", s.IconLocation)
        except Exception as e: P(l, repr(e)[:80])
    show_bar("11 pinned"); u.PostMessageW(h, 0x10, 0, 0); time.sleep(4); show_bar("12 pinned, its window closed")
    try:
        x = find("Restalker"); 
        if x: x[0].Click(simulateMove=False); time.sleep(5); P("  the pinned icon pressed while closed ran our command:", os.path.exists(os.path.join(W, "opened.txt")))
    except Exception as e: P(repr(e)[:120])
# ---- the taskbar itself starts afresh (it does after a crash or a display change)
[x.kill() for x in psutil.process_iter(["name"]) if (x.info["name"] or "").lower() == "explorer.exe"]; time.sleep(3)
if not u.FindWindowW("Shell_TrayWnd", None): subprocess.Popen(["explorer.exe"])
time.sleep(12); show_bar("13 the taskbar started afresh"); TB2 = comtypes.client.CreateObject(GUID("{56FDF344-FD6D-11d0-958A-006097C9A090}"), interface=ITaskbarList); TB2.HrInit(); TB = TB2
hide(); time.sleep(3); show_bar("13b taken away again"); look("at the end")
try:
    from PIL import ImageGrab
    im = ImageGrab.grab(); im = im.crop((0, im.height - 60, im.width, im.height)); im.save(os.path.join(W, "bar.png")); import base64; P("=== SHOT", base64.b64encode(open(os.path.join(W, "bar.png"), "rb").read()).decode())
except Exception as e: P(repr(e)[:100])
P("END")
