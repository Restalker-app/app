"""v174: Start again and Close on a REAL Windows machine, by the helper beside the program (keeper.py), 10 times each: half of them while
the program is FROZEN (it answers nothing - what the owner's PC did), the first ones with an OLD start file whose window waits for a key.
usage: py tools/pc_win_keeper_test.py <work folder> <update zip>"""
import json, os, shutil, subprocess, sys, time, urllib.request, zipfile
W = os.path.abspath(sys.argv[1]); shutil.rmtree(W, ignore_errors=True); os.makedirs(W)
print(subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "pc_starter.py"), os.path.abspath(sys.argv[2]), os.path.join(W, "n.zip")], capture_output=True, text=True).stdout[:300])
zipfile.ZipFile(os.path.join(W, "n.zip")).extractall(W); F = os.path.join(W, "Restalker"); B = "http://127.0.0.1:8001"
import psutil
OLD = "@echo off\r\ntitle Restalker\r\ncd /d \"%~dp0\"\r\necho Starting the Restalker app...\r\npy app.py\r\necho.\r\necho The app stopped.\r\npause\r\n"


def call(u, post=False, t=4):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, data=b"" if post else None, method="POST" if post else "GET"), timeout=t) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except Exception:
        return None


def wait(fn, s):
    t = time.time()
    while time.time() - t < s:
        v = fn()
        if v: return v
        time.sleep(1)


def main_pid():
    for c in psutil.net_connections("tcp"):
        if c.laddr and c.laddr.port == 8001 and c.status == "LISTEN": return c.pid


def keeper_born(pid):
    """when that process started (a number is given out again quickly on Windows: the same number is not the same process)"""
    try: return psutil.Process(pid).create_time()
    except Exception: return None


def windows():
    """the command windows of Restalker that are open now"""
    n = []
    for p in psutil.process_iter(["pid", "name", "cmdline"]):
        c = " ".join(p.info["cmdline"] or [])
        if (p.info["name"] or "").lower() == "cmd.exe" and ("start_app" in c or "app.py" in c): n.append(p.pid)
    return n


def helper():
    k = wait(lambda: (lambda d: d if d and d.get("port") else None)(call(B + "/api/keeper")), 40)
    return k and (lambda what, post=False: call(f"http://127.0.0.1:{k['port']}/{what}?w={k['word']}", post))


def new_boot(old):
    return wait(lambda: (lambda x: x if x and x.get("boot") and x["boot"] != old else None)(call(B + "/api/status")), 260)


res = []
open(os.path.join(F, "start_app.bat"), "w", newline="").write(OLD)
subprocess.Popen(["cmd", "/c", "start_app.bat"], cwd=F, creationflags=0x00000010)
s = new_boot(None)
print("started with an old start file:", bool(s), s and s.get("version"), "windows", windows(), flush=True)
for i in range(int(os.environ.get("RK_ROUNDS", 10))):
    frozen = i % 2 == 1; stop = i % 4 < 2
    h = helper(); s = call(B + "/api/status") or {}; old, w0 = main_pid(), windows(); born0 = keeper_born(old)
    if not h or not old:
        res.append(("again", i, frozen, False, "no helper" if old else "no program")); print(res[-1], flush=True)
        if not old: subprocess.Popen(["cmd", "/c", "start_app.bat"], cwd=F, creationflags=0x00000010); new_boot(None)
        continue
    if stop: call(B + "/api/stop", True, 15); wait(lambda: (call(B + "/api/status") or {}).get("stopped"), 40)
    if frozen:
        psutil.Process(old).suspend()
        if i == 1: print("   (what v173 did: its own Start again while frozen ->", call(B + "/api/start_again", True, 8), ")", flush=True)
    t = time.time(); r = h("again", True) or wait(lambda: (h("state") or {}).get("state") in ("closing", "opening", "up"), 20); s2 = new_boot(s.get("boot")); took = time.time() - t
    time.sleep(3); w1 = windows()
    ok = bool(r and s2 and keeper_born(old) != born0 and not set(w0) & set(w1) and len(w1) <= 1)
    res.append(("again", i, frozen, ok, f"{took:.0f} s, windows before {w0} after {w1}")); print("PASS" if ok else "FAIL", res[-1], flush=True)
    if not ok:
        print("   why: button", str(r)[:120], "| new copy", bool(s2), "| old", old, born0, "now", keeper_born(old), "| state", str(h("state"))[:200], flush=True)
        for fn_, n_ in (("restalker_restart.log", 25), ("debug.log", 45)):
            try: print("   --- " + fn_, *[x.rstrip()[:230] for x in open(os.path.join(F, fn_), encoding="utf-8", errors="replace")][-n_:], sep="\n     ", flush=True)
            except Exception as e: print("   no", fn_, e)
if os.environ.get("RK_ONLY_AGAIN"): print("KEEPER SUMMARY", sum(1 for r in res if r[3]), "of", len(res)); os._exit(0)
b = open(os.path.join(F, "start_app.bat"), "rb").read()
res.append(("file", 0, False, b"start /min" in b.replace(b'"Restalker" ', b"") and os.path.exists(os.path.join(F, "start_app_old.bat")), "the old start file was replaced by the current one"))
print("PASS" if res[-1][3] else "FAIL", res[-1], flush=True)
for i in range(10):
    frozen = i % 2 == 1
    h = helper(); old = main_pid(); b0 = (call(B + "/api/status") or {}).get("boot")
    if not h or not old:
        res.append(("close", i, frozen, False, "no helper / program")); print(res[-1], flush=True); break
    if frozen: psutil.Process(old).suspend()
    t = time.time(); r = h("close", True) or True; st = wait(lambda: (h("state") or {}).get("state") == "closed", 60); took = time.time() - t
    time.sleep(2); left = windows()
    ok = bool(r and st and not psutil.pid_exists(old) and main_pid() is None and not left)
    print("PASS" if ok else "FAIL", ("close", i, frozen, ok, f"{took:.0f} s, windows left {left}"), flush=True)
    r2 = h("again", True); up = new_boot(b0)
    ok2 = bool(r2 and up)
    print("PASS" if ok2 else "FAIL", ("open after close", i, ok2), flush=True)
    res.append(("close", i, frozen, ok and ok2, ""))
# ---- v174: the library that drives the browsers is damaged (what an install ended half way leaves): the next start puts it back
chk = lambda: subprocess.run(["py", "-c", "import playwright.sync_api"], capture_output=True).returncode == 0
print("library whole after all rounds:", chk(), flush=True)
wait(lambda: not any("-m pip install" in " ".join(p.info["cmdline"] or []) for p in psutil.process_iter(["cmdline"])), 240)
res.append(("library", 0, False, chk(), "whole after 20 rounds")); print("PASS" if res[-1][3] else "FAIL", res[-1], flush=True)
for n_ in range(3):
    h = helper(); b0 = (call(B + "/api/status") or {}).get("boot")
    where = subprocess.run(["py", "-c", "import playwright,os;print(os.path.dirname(playwright.__file__))"], capture_output=True, text=True).stdout.strip()
    h("close", True); wait(lambda: (h("state") or {}).get("state") == "closed", 60); time.sleep(2)
    shutil.rmtree(os.path.join(where, "sync_api"), ignore_errors=True); broken = not chk()
    h("again", True); new_boot(b0); t = time.time(); back = wait(chk, 420)
    try: print("   its log:", *[x.strip()[:260] for x in open(os.path.join(F, "debug.log"), encoding="utf-8", errors="replace") if "[browsers]" in x or "as a browser for the store checks" in x][-12:], sep="\n     ", flush=True)
    except Exception as e: print("   no log", e)
    res.append(("library", 1 + n_, False, bool(broken and back), f"damaged on purpose, put back {time.time() - t:.0f} s after the start")); print("PASS" if res[-1][3] else "FAIL", res[-1], flush=True)
    wait(lambda: not any("-m pip install" in " ".join(p.info["cmdline"] or []) for p in psutil.process_iter(["cmdline"])), 240)
time.sleep(5)
print("helpers running:", [p.pid for p in psutil.process_iter(["cmdline"]) if "keeper.py" in " ".join(p.info["cmdline"] or [])])
print(open(os.path.join(F, "restalker_restart.log"), encoding="utf-8", errors="replace").read()[-9000:])
print("KEEPER SUMMARY", sum(1 for r in res if r[3]), "of", len(res), "PASS" if all(r[3] for r in res) else "FAIL")
# (the program is closed first: it holds the alert browser's folder)
h = helper(); h("close", True); wait(lambda: (h("state") or {}).get("state") == "closed", 60); time.sleep(3)
# ---- the trackers' alert sign-ups on this real Windows machine, with the program's own alert browser (a visitor, not signed in anywhere)
code = r"""
import sys, os, time, json
sys.path.insert(0, os.getcwd()); os.environ["RK_TEST_NOEXIT"] = "1"
import push_listener as p
m = p.manager()
m.configure([dict(t) for t in p.BUILTIN], [], "t_events.csv", lambda s: print("LOG", str(s)[:260], flush=True), None)
m.set_recording(True)
t = time.time(); best = {}
while time.time() - t < 420:
    time.sleep(5)
    st = m.snapshot().get("trackers") or {}
    best = {k: (v.get("push_subscriptions"), v.get("service_workers"), str(v.get("signup_note"))[:200]) for k, v in st.items()}
    if all((best.get(k) or (0,))[0] for k in ("hotstock", "trackalacker")): break
print("TRACKERS " + json.dumps(best) + " after %d s" % (time.time() - t), flush=True)
p.stop_browser(); os._exit(0)
"""
try:
    print(subprocess.run(["py", "-c", code], cwd=F, capture_output=True, text=True, timeout=600).stdout[-5000:])
except Exception as e:
    print("TRACKERS not tested:", e)
