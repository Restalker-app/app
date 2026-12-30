"""v177: a message box of one of the program's own browsers is closed; everything else is left alone (the rule, with a stand-in for Windows)."""
import sys, os; sys.path.insert(0, sys.argv[1]); import taskbar
class B:
    def __init__(s): s.b = [(5, "Profile error occurred")]; s.closed = []; s.err = False
    def tray(s): return 1
    def reset(s): pass
    def windows(s): return []
    def ours(s, p): return False
    def black(s): return None
    def own(s): return []
    def boxes(s):
        if s.err: raise OSError("x")
        return list(s.b)
    def shut(s, h): s.closed.append(h); s.b = [x for x in s.b if x[0] != h]
ok = bad = 0
def T(n, v, x=""):
    global ok, bad; ok += bool(v); bad += not v; print("PASS" if v else "FAIL", n, x)
b = B(); said = []; t = taskbar.Bar(b, log=said.append); t.step(100.0); T("a box is closed at the first look, and said", b.closed == [5] and len(said) == 1 and "Profile error" in said[0], said)
t.step(103.0); T("closed once only", b.closed == [5])
for i in range(30): b.b = [(100 + i, "Firefox")]; t.step(110.0 + 3 * i)
T("again and again: every one closed, the log is not flooded", len(b.closed) == 31 and len(said) <= 5, (len(b.closed), len(said)))
class Old(B): boxes = None
o = Old(); del Old.boxes
T("text() still works", isinstance(taskbar.text(), str))
# which windows count: the real rule, with made-up windows
import types, psutil
class W(taskbar._Win):
    def __init__(s): s.u = types.SimpleNamespace(IsWindowVisible=lambda h: True, EnumWindows=lambda f, l: [f(h, 0) for h in P]); s.ENUM = lambda f: f
    def cls(s, h): return P[h][0]
    def pid(s, h): return h
    def title(s, h): return P[h][3]
P = {1: ("#32770", "chrome.exe", ["chrome.exe", "--rk-store=buyer"], "Profile error occurred"), 2: ("#32770", "chrome.exe", ["chrome.exe"], "yours"), 3: ("#32770", "firefox.exe", ["firefox.exe", "-no-remote", "-headless", "-profile", "C:/R/buyer_profile_firefox"], "Firefox"),
     4: ("#32770", "firefox.exe", ["firefox.exe", "-no-remote", "-profile", "C:/R/buyer_profile_firefox"], "a sign-in window you use: Save as"), 5: ("#32770", "notepad.exe", ["notepad.exe", "--rk-store=x"], "Save"), 6: ("Chrome_WidgetWin_1", "chrome.exe", ["chrome.exe", "--rk-store=buyer"], "a page"),
     7: ("#32770", "firefox.exe", ["C:/Program Files/Mozilla Firefox/firefox.exe"], "yours"), 8: ("#32770", "gone", None, "gone")}
class Pr:
    def __init__(s, p):
        if P[p][2] is None: raise psutil.NoSuchProcess(p)
        s.p = p
    def name(s): return P[s.p][1]
    def cmdline(s): return P[s.p][2]
psutil.Process = Pr
T("only the boxes of the working browsers", sorted(h for h, _ in W().boxes()) == [1, 3], W().boxes())
print(ok, "pass", bad, "fail")
