"""v177: a browser folder last used by a NEWER built-in browser is made readable for the older one: with a real Chromium.
usage: xvfb-run -a python3 fit_test.py <program folder> <chrome>     (the folder is aged forward: a browser from the future used it last)"""
import os, shutil, subprocess, sys, tempfile, time, json, urllib.request
D, OLD = sys.argv[1:3]; NEW = OLD; sys.path.insert(0, D); os.environ["RK_NO_START"] = "1"
import browser_fetch as b
from playwright.sync_api import sync_playwright
ok = bad = 0
def say(n, c, *x):
    global ok, bad
    ok += bool(c); bad += not c; print("PASS" if c else "FAIL", n, *x, flush=True)
v1 = b.exe_version(OLD); say("1 its version is read", v1, v1)
def wins():
    """the windows on the screen whose name says "Profile error" (every depth)"""
    from Xlib import display
    d = display.Display(); out = []
    def walk(w, n=0):
        try: t = w.get_full_property(d.intern_atom("_NET_WM_NAME"), 0); t = (t.value.decode() if t else "") or w.get_wm_name() or ""
        except Exception: t = ""
        if "rofile" in str(t): out.append(str(t)[:80])
        if n < 4:
            try:
                for c in w.query_tree().children: walk(c, n + 1)
            except Exception: pass
    walk(d.screen().root); d.close(); return out
def run(exe, prof, port, js=None, secs=6):
    p = subprocess.Popen([exe, "--no-sandbox", f"--user-data-dir={prof}", f"--remote-debugging-port={port}", "--no-first-run", "--password-store=basic", "--rk-store=buyer", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    out = None
    try:
        with sync_playwright() as pw:
            for _ in range(40):
                try: br = pw.chromium.connect_over_cdp(f"http://127.0.0.1:{port}"); break
                except Exception: time.sleep(0.5)
            time.sleep(secs); w = wins(); c = br.contexts[0]
            if js == "write":
                c.add_cookies([{"name": "signed", "value": "in", "domain": "store.test", "path": "/", "expires": time.time() + 9e6}])
                pg = c.new_page(); c.route("**/*", lambda r: r.fulfill(status=200, content_type="text/html", body="<form><input name=q autocomplete=on></form>hi")); pg.goto("http://store.test/a"); pg.evaluate("localStorage.setItem('kept','yes')"); time.sleep(3)
                out = True
            else:
                ck = {x["name"]: x["value"] for x in c.cookies()}; pg = c.new_page(); c.route("**/*", lambda r: r.fulfill(status=200, content_type="text/html", body="hi")); pg.goto("http://store.test/a"); out = (ck.get("signed"), pg.evaluate("localStorage.getItem('kept')"))
            s = br.new_browser_cdp_session(); 
            try: s.send("Browser.close")
            except Exception: pass
    finally:
        time.sleep(2); p.terminate(); p.wait(10)
    return out, w
T = tempfile.mkdtemp(); A, B = T + "/a", T + "/b"
say("2 the newer one uses the folder first", run(NEW, A, 9811, "write")[0]); shutil.copytree(A, B, symlinks=True)
# (the folder of a browser two years newer: its lists carry version numbers the older one refuses)
import sqlite3
for X in (A, B):
    for n in ("Web Data", "History", "Favicons", "Top Sites", "Login Data", "Account Web Data"):
        if not os.path.exists(f"{X}/Default/{n}"): print("   (no", n + ")"); continue
       
        c = sqlite3.connect(f"{X}/Default/{n}"); c.execute("update meta set value=99999 where key in ('version','last_compatible_version')"); c.commit(); c.close()
    open(X + "/Last Version", "w").write(str(int(v1.split(".")[0]) + 3) + ".0.1.2")
r, w = run(OLD, A, 9812); print("   without the repair:", r, w); say("3 without the repair the older one puts up its box", bool(w))
said = []; n = b.fit_profile(B, OLD, said.append); say("4 the lists are laid aside, it is said once", n >= 2 and len(said) == 1, n, said)
r, w = run(OLD, B, 9813); say("5 with it: no box, still signed in, what pages kept is there", not w and r == ("in", "yes"), r, w)
say("6 the same browser again: nothing to do", b.fit_profile(B, OLD, said.append) == 0 and b.fit_profile(B, NEW, said.append) == 0 and len(said) == 1, said[1:])
say("7 a folder that does not exist, or cannot be read, stops nothing", b.fit_profile(T + "/none", OLD, said.append) == 0 and b.fit_profile(B, "/nope/chrome", said.append) == 0)
say("8 Firefox is told that it may", os.environ.get("MOZ_ALLOW_DOWNGRADE") == "1")
# names as they are on Windows
W = tempfile.mkdtemp(); open(W + "/161.0.8219.4.manifest", "w").close(); open(W + "/chrome.exe", "w").close(); G = tempfile.mkdtemp(); [os.makedirs(f"{G}/{x}") for x in ("148.0.7778.96", "149.0.1.2", "Dictionaries")]
say("9 the version is read from the names on Windows (built-in and ordinary Chrome)", b.exe_version(W + "/chrome.exe") == "161.0.8219.4" and b.exe_version(G + "/chrome.exe") == "149.0.1.2", b.exe_version(W + "/chrome.exe"), b.exe_version(G + "/chrome.exe"))
print("RESULT", "ALL PASS" if not bad else "SOME FAILED", ok, bad); shutil.rmtree(T, ignore_errors=True); os._exit(bool(bad))
