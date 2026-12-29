"""v176: which icons leave the taskbar, what the pinned icon does, which page keeps the lead. usage: pc_v176_test.py [program folder]"""
import json, os, sys, tempfile, threading, time, http.server
F = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "."); sys.path.insert(0, F); os.chdir(tempfile.mkdtemp())
import taskbar as T
N = [0, 0]
def ok(n, c, more=""): N[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + n + ("" if c else f"  | {more}"), flush=True)
class Fake:
    """a taskbar and windows: w[h] = [process, off the screens, title]; bar = the windows whose icon shows"""
    def __init__(s): s.t = 77; s.w = {}; s.o = set(); s.bar = set(); s.blk = None; s.owns = {}; s.calls = 0; s.resets = 0; s.fail = False
    def add(s, h, pid, off, ours): s.w[h] = [pid, off]; s.bar.add(h); (s.o.add(pid) if ours else None)
    def tray(s): return s.t
    def reset(s):
        s.resets += 1
        if s.fail: raise OSError("not ready")
    def windows(s): return [(h, p, o) for h, (p, o) in s.w.items()]
    def ours(s, p): return p in s.o
    def away(s, h): s.calls += 1; s.bar.discard(h); return True
    def back(s, h): s.bar.add(h); return True
    def black(s): return s.blk
    def own(s): return list(s.owns)
    def identity(s, h): return s.owns[h]
    def dress(s, h, c, i): s.owns[h] = T.ID; s.cmd = c; return True
f = Fake(); b = T.Bar(f, "CMD", "ICO", lambda m: None); t = 1000.0
f.add(1, 10, False, False); f.add(2, 11, True, True); f.add(3, 12, True, True); f.add(4, 13, False, True); f.add(5, 14, True, False)
b.step(t); ok("1 parked windows of the program lose their icon, everything else keeps it", f.bar == {1, 4, 5}, f.bar)
b.step(t + .5); c = f.calls; b.step(t + 1); ok("2 no repeated calls within 5 s", f.calls == c); b.step(t + 6); ok("3 ... and taken away again after 5 s", f.calls == c + 2)
f.w[2][1] = False; b.step(t + 7); ok("4 put on the screen on purpose: its icon is back", 2 in f.bar); f.w[2][1] = True; b.step(t + 8); ok("5 parked again: gone again", 2 not in f.bar)
f.w[4][1] = True; b.step(t + 8.5); ok("6 a sign-in window that is parked after Done loses it too", 4 not in f.bar)
del f.w[3]; f.add(3, 99, False, False); f.bar.discard(3); b.step(t + 9); ok("7 a window number used again by a program of yours is left alone", 3 not in f.bar and 3 not in b.gone)
f.t = 0; b.step(t + 10); f.t = 78; f.bar = set(f.w); b.step(t + 11); ok("8 a taskbar started afresh: taken away again at once", f.bar == {1, 3, 5} and f.resets == 2, (f.bar, f.resets))
f.t = 79; f.fail = True
try: b.step(t + 12); r = False
except OSError: r = True
f.fail = False; f.bar = set(f.w); b.step(t + 13); ok("9 a taskbar that is not ready yet is asked again", r and f.bar == {1, 3, 5}, f.bar)
f.w[50] = [500, True]; f.bar.add(50); f.blk = (50, True); b.step(t + 14); ok("10 the black window, minimized: no icon", 50 not in f.bar and T.stats["black"]); f.w[50][1] = False; f.blk = (50, False); b.step(t + 15); ok("11 opened by you: it has one", 50 in f.bar)
f.blk = (50, True); b.step(t + 16); f.blk = None; del f.w[50]; b.step(t + 17); ok("12 closed: nothing left of it", b.black == 0 and 50 not in b.gone)
f.owns = {60: "Chrome.localhost_/"}; b.step(t + 20); ok("13 Restalker's window gets its own identity and start command", f.owns[60] == T.ID and f.cmd == "CMD"); f.owns[60] = "Chrome.localhost_/"; b.step(t + 23); ok("14 and gets it back when Chrome changes it", f.owns[60] == T.ID)
import re
for s, w in (("Restalker", 1), ("Restalker - py  app.py", 1), ("Administrator:  Restalker", 1), ("Command Prompt", 0), ("C:\\Users\\me - Restalker", 0), ("Restalkers", 0)): ok(f"15 black window by its name: {s!r}", bool(re.fullmatch(T.BLACK_TITLE, s)) == bool(w))
p = T.picture(os.getcwd()); d = open(p, "rb").read(); ok("16 the picture is a Windows icon with the small and large sizes", d[:4] == b"\0\0\1\0" and d[4] == 9, d[:6])
ok("17 the start command names this folder and 'open'", T.command("X:\\R").endswith('taskbar.py" open') and '"X:\\R' in T.command("X:\\R"), T.command("X:\\R"))
# the pinned icon
shown = []; T.show_page = lambda u, opener=None: shown.append(u) or "shown"; coming = [False]; T._on_its_way = lambda f: coming[0]
def server(port, answer=True):
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(s):
            if not answer: time.sleep(30)
            s.send_response(200); s.send_header("Content-Length", "11"); s.end_headers(); s.wfile.write(b'{"boot": 1}')
        def log_message(s, *a): pass
    q = http.server.ThreadingHTTPServer(("127.0.0.1", port), H); q.daemon_threads = True; threading.Thread(target=q.serve_forever, daemon=True).start(); return q
W = os.getcwd(); begun = []
q = server(18101); ok("18 it runs: its window is shown, nothing is started", T.open_restalker(W, 18101, begin=lambda: begun.append(1)) == "shown" and not begun and shown == ["http://localhost:18101"])
q2 = server(18102, False); t0 = time.time(); ok("19 it runs but is busy: never started a second time", T.open_restalker(W, 18102, begin=lambda: begun.append(1)) == "shown" and not begun, time.time() - t0)
srv = []; win = lambda up: [time.sleep(.2) for _ in range(60) if not up()]
r = T.open_restalker(W, 18103, window=win, begin=lambda: (begun.append(1), threading.Timer(1.5, lambda: srv.append(server(18103))).start())); ok("20 it is off: it is started, and the waiting window ends when it answers", r == "started" and begun == [1], r)
res = []; T.START_WAIT = 6
th = threading.Thread(target=lambda: res.append(T.open_restalker(W, 18104, window=win, begin=lambda: begun.append(2)))); th.start(); time.sleep(.6); r = T.open_restalker(W, 18104, window=win, begin=lambda: begun.append(3)); th.join()
ok("21 pressed twice while it starts: started once", r == "starting" and begun == [1, 2], (r, begun))
coming[0] = True; threading.Timer(1.0, lambda: srv.append(server(18105))).start(); r = T.open_restalker(W, 18105, window=win, begin=lambda: begun.append(4)); ok("22 it is starting another way (the PC was just switched on): only waited for", r == "started" and 4 not in begun, (r, begun)); coming[0] = False
def bad(up): raise RuntimeError("no screen")
r = T.open_restalker(W, 18106, window=bad, begin=lambda: (begun.append(5), srv.append(server(18106)))); ok("23 no waiting window possible: it still works", r == "started")
import export; ok("24 the start file gives the black window its icon back after a problem", "py taskbar.py show" in export.START_BAT.split("if errorlevel 1", 1)[1].split("MessageBox")[0]); ok("25 this part is in a copy for another PC", any(n == "taskbar.py" for _, n in export._program_entries()))
print(f"{N[0]} passed, {N[1]} failed"); os._exit(1 if N[1] else 0)
