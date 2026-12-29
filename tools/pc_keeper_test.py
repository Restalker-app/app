"""v174: Start again and Close by the helper beside the program (keeper.py) - the real program, its real page in a real browser.
Rounds: the program answers / it is stuck (frozen, answers nothing). usage: python3 pc_keeper_test.py <program folder>"""
import sys, os, time, json, signal, subprocess, urllib.request
P = os.path.abspath(sys.argv[1])
env = {k: v for k, v in os.environ.items() if k.lower() not in ("https_proxy", "http_proxy")}
env.update(RK_TEST_NOEXIT="1", RK_TEST_KEEPER="1")
out = []
def say(n, ok, more=""):
    out.append(bool(ok)); print(("PASS " if ok else "FAIL ") + n + (("  | " + str(more)[:300]) if more else ""), flush=True)
op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
def call(u, post=False, t=3, **h):
    try:
        r = urllib.request.Request(u, data=b"" if post else None, headers=h, method="POST" if post else "GET")
        with op.open(r, timeout=t) as f: return json.loads(f.read())
    except urllib.error.HTTPError as e: return {"http": e.code}
    except Exception: return None
B = "http://127.0.0.1:8001"
def wait(fn, s):
    t = time.time()
    while time.time() - t < s:
        v = fn()
        if v: return v
        time.sleep(0.5)
import psutil
def pids(word): return [p.pid for p in psutil.process_iter(["cmdline"]) if word in " ".join(p.info["cmdline"] or []) and "keeper_test" not in " ".join(p.info["cmdline"] or [])]
def main_pid():
    for c in psutil.net_connections("tcp"):
        if c.laddr and c.laddr.port == 8001 and c.status == "LISTEN": return c.pid
subprocess.Popen([sys.executable, "app.py"], cwd=P, env=env, stdout=open("/tmp/keeper_app.log", "w"), stderr=subprocess.STDOUT, start_new_session=True)
s = wait(lambda: call(B + "/api/status"), 60)
say("1 the program is up", s, s and s.get("version"))
k = wait(lambda: (lambda d: d if d and d.get("port") else None)(call(B + "/api/keeper")), 20)
say("2 its helper runs beside it and the page is told where", k and k["port"] != 8001, k and k["port"])
K = f"http://127.0.0.1:{k['port']}"
say("3 it answers only with the word", call(K + "/state")["http"] == 403 and call(K + "/state?w=" + k["word"])["ok"] is True)
say("4 another web page cannot use it, even with the word", call(K + "/close?w=" + k["word"], True, Origin="https://evil.example") == {"http": 403})
say("5 nor through another name of this PC (a name that points here)", call(K + "/close?w=" + k["word"], True, Host="evil.example:8002") == {"http": 403})
from playwright.sync_api import sync_playwright
def go(pg, u):                       # (the page may be loading itself afresh in that very moment - the new copy just answered)
    for i in range(5):
        try: return pg.goto(u, wait_until="domcontentloaded")
        except Exception:
            if i == 4: raise
            time.sleep(1.5)
with sync_playwright() as pw:
    b = pw.chromium.launch(); pg = b.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    n = 6
    for label, host, freeze, stop in (("the program answers", "localhost", False, True), ("the program is stuck after Stop", "127.0.0.1", True, True), ("the program is stuck while watching", "localhost", True, False)):
        go(pg, f"http://{host}:8001/"); pg.wait_for_function("KEEPER && KEEPER.port", timeout=20000)
        boot = (wait(lambda: call(B + "/api/status"), 20) or {}).get("boot"); old = main_pid()
        if stop:
            pg.evaluate("stopWatch()"); pg.wait_for_selector("#startAgainBtn", timeout=60000)
        if freeze: os.kill(old, signal.SIGSTOP)
        t = time.time()
        if stop: pg.click("#startAgainBtn")
        else: pg.evaluate("startAgain()")
        s2 = wait(lambda: (lambda x: x if x and x.get("boot") and x["boot"] != boot else None)(call(B + "/api/status")), 90)
        say(f"{n} START AGAIN, {label}: a new copy answers", s2 and not psutil.pid_exists(old) or (s2 and psutil.Process(old).status() == "zombie"), f"{time.time() - t:.0f} s"); n += 1
        try:
            pg.wait_for_function("(b) => document.getElementById('statusText') && !/STARTING AGAIN/.test(document.getElementById('statusText').innerText)", timeout=60000); fresh = True
        except Exception: fresh = False
        say(f"{n} ... and the page is alive again by itself", fresh, pg.inner_text("#statusText")[:80]); n += 1
        wait(lambda: len(pids("keeper.py")) == 1, 40)
        say(f"{n} ... with one helper, not two", len(pids("keeper.py")) == 1, pids("keeper.py")); n += 1
    for label, freeze in (("the program answers", False), ("the program is stuck", True)):
        go(pg, "http://localhost:8001/"); pg.wait_for_function("KEEPER && KEEPER.port", timeout=20000)
        old = main_pid()
        if freeze: os.kill(old, signal.SIGSTOP)
        t = time.time(); pg.evaluate("quitApp()")
        gone = wait(lambda: call(B + "/api/status") is None and main_pid() is None, 40)
        say(f"{n} CLOSE, {label}: the program is gone", gone, f"{time.time() - t:.0f} s"); n += 1
        pg.wait_for_function("/CLOSED/.test(document.getElementById('statusText').innerText)", timeout=50000)
        say(f"{n} ... and the page says so", True, pg.inner_text("#statusText")[:110]); n += 1
        pg.wait_for_timeout(1500)
        if not freeze:
            pg.evaluate("startAgain()")
            say(f"{n} START AGAIN on the closed page opens it", wait(lambda: call(B + "/api/status"), 90)); n += 1
            wait(lambda: (call(B + "/api/keeper") or {}).get("port"), 30)
    say(f"{n} no error on the page", not errs, errs[:3])
    b.close()
for q in pids("keeper.py") + pids("app.py"):
    try: os.kill(q, 9)
    except Exception: pass
time.sleep(1)
subprocess.Popen([sys.executable, "app.py"], cwd=P, env=env, stdout=open("/tmp/keeper_app2.log", "w"), stderr=subprocess.STDOUT, start_new_session=True)
def quick():
    r = None; t = time.time()
    while r is None and time.time() - t < 60: r = call(B + "/api/status", t=1); time.sleep(0.05)
    return r
quick(); r = call(B + "/api/stop", True, 10); time.sleep(12); s = call(B + "/api/status") or {}
say("v175 Stop pressed in the very first seconds: it stays stopped (until v174 the automatic start undid it)", r and s.get("stopped") and not s.get("running"), (r, s.get("stopped"), s.get("running")))
sf = open(os.path.join(P, "start_app.bat"), "rb").read()
say("the start file in the folder is the current one", b"stopped because of a problem" in sf and b"\r\n" in sf)
print(open(os.path.join(P, "restalker_restart.log"), encoding="utf-8").read()[-3500:])
for q in pids("keeper.py") + pids("app.py"):
    try: os.kill(q, 9)
    except Exception: pass
print("ALL PASS" if all(out) else "SOME FAILED", f"{sum(out)}/{len(out)}")
