"""The program's own priority keeper, old and new, on a real Windows PC with other work going on: Amazon's page in five buying browsers at the same moment."""
import sys, os, time, subprocess, tempfile, threading, statistics as st, psutil
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "cand")); import cpu_old, cpu_new
from playwright.sync_api import sync_playwright
W = tempfile.mkdtemp(); CH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"; U = "https://www.amazon.com/dp/B0GXC89N66"; me = psutil.Process()
JS = "() => !!document.querySelector('#availability, #outOfStock, #buybox, #add-to-cart-button, #buy-now-button')"
def one(port, mark, go, out, rounds):
    p = subprocess.Popen([CH, f"--remote-debugging-port={port}", f"--user-data-dir={os.path.join(W, str(port))}", "--no-first-run", "--window-position=-32000,-32000", "--disable-renderer-backgrounding", "--disable-background-timer-throttling", "--disable-backgrounding-occluded-windows", f"--rk-store={mark}", "about:blank"]); time.sleep(8)
    try:
        with sync_playwright() as pw:
            ctx = pw.chromium.connect_over_cdp(f"http://127.0.0.1:{port}", timeout=60000).contexts[0]; pg = ctx.new_page(); pg.goto("https://www.amazon.com/robots.txt")
            for r in range(rounds):
                go.wait(120); t = time.time()
                try: pg.goto(U, wait_until="commit", timeout=40000); pg.wait_for_function(JS, timeout=40000, polling=50); b = time.time() - t; pg.wait_for_function("() => document.readyState !== 'loading'", timeout=40000, polling=50); out.append((b, time.time() - t))
                except Exception as e: out.append((None, None))
                pg.goto("https://www.amazon.com/robots.txt"); go.wait(120)
    except Exception as e: print('NOTE', port, str(e)[:150], flush=True); go.abort()
    finally: p.kill()
port = 9800
for name, mod in (("v176", cpu_old), ("new", cpu_new), ("v176", cpu_old), ("new", cpu_new)):
    out = []; go = threading.Barrier(5); B = [subprocess.Popen([sys.executable, "-c", "while 1: pass"]) for _ in range(3)]; stop = [False]
    def keep():
        while not stop[0]: mod.apply_priorities(psutil, me, False, kids=[k for k in me.children(recursive=True) if k.pid not in {b.pid for b in B}]); time.sleep(3)
    k = threading.Thread(target=keep); k.start(); th = [threading.Thread(target=one, args=(port + i, "buy-chrome" if i % 2 else "buy-edge", go, out, 5)) for i in range(5)]; port += 10
    r = subprocess.Popen([CH, f"--remote-debugging-port={port+7}", f"--user-data-dir={os.path.join(W, 'rd'+str(port))}", "--no-first-run", "--window-position=-32000,-32000", "--rk-store=target", "about:blank"])
    [t.start() for t in th]; time.sleep(25); L = {}
    for c in me.children(recursive=True):
        try: L.setdefault("busy" if c.pid in {b.pid for b in B} else "reader" if c.pid == r.pid or c.ppid() == r.pid else "buying" if "chrome" in c.name() else c.name(), []).append(str(c.nice()).split(".")[-1])
        except Exception: pass
    [t.join(400) for t in th]; stop[0] = True; k.join(); [b.kill() for b in B]; r.kill(); ok = [x for x in out if x[0]]
    print("ROW", name, "buy box", round(st.median(x[0] for x in ok), 2) if ok else None, "s | page read", round(st.median(x[1] for x in ok), 2) if ok else None, "| slowest", round(max(x[1] for x in ok), 1) if ok else None, "| ok", len(ok), "of", len(out), "| priorities", {a: sorted(set(b)) for a, b in L.items()}, flush=True)
