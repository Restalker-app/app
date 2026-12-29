"""Best Buy: do the program's own data looks make Best Buy cut off its product pages? mode load = the program's pace (2 looks a second), then a stop; control = the same page visits without the looks."""
import sys, os, time, subprocess, tempfile, threading
from playwright.sync_api import sync_playwright
MODE = sys.argv[1]; W = tempfile.mkdtemp(); T0 = time.time(); P = lambda *a: print("ROW", MODE, f"{time.time()-T0:6.0f}s", *a, flush=True)
EXE = {"chrome": r"C:\Program Files\Google\Chrome\Application\chrome.exe", "edge": r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"}
U = ["https://www.bestbuy.com/product/wizards-of-the-coast-magic-the-gathering-reality-fracture-secret-lair-bundle/JJ8VP7ZRRC", "https://www.bestbuy.com/product/x/JJ8VP74ST6", "https://www.bestbuy.com/product/x/JJ8VP74PFT"]
D = "https://www.bestbuy.com/api/3.0/priceBlocks?skus=6697212,6697164,6686925,13164547"
stop = time.time() + float(sys.argv[2]) * 60; LOAD = [MODE == "load"]; N = {"ok": 0, "bad": 0}; LAST = [""]
def run(k, port):
    p = subprocess.Popen([EXE[k], f"--remote-debugging-port={port}", f"--user-data-dir={os.path.join(W, k)}", "--no-first-run", "--no-default-browser-check", "--mute-audio", "--window-size=1280,900", "--disable-backgrounding-occluded-windows", "--disable-renderer-backgrounding", "--disable-background-timer-throttling", "--window-position=-32000,-32000", "about:blank"])
    time.sleep(6)
    try:
        with sync_playwright() as pw:
            ctx = pw.chromium.connect_over_cdp(f"http://127.0.0.1:{port}", timeout=60000).contexts[0]; light = ctx.new_page()
            try: light.goto("https://www.bestbuy.com/robots.txt", wait_until="domcontentloaded", timeout=20000)
            except Exception as e: P(k, "light page:", str(e)[:80])
            i = 0; nxt = 0; phase = None
            while time.time() < stop:
                now = time.time() - T0
                ph = "before" if now < 150 else ("looks" if LOAD[0] else "no looks") if time.time() < stop - 420 else "after the looks"
                if ph != phase: P(k, "PHASE", ph, "| data looks so far", dict(N), LAST[0]); phase = ph
                if time.time() >= nxt:
                    nxt = time.time() + (40 if ph == "before" else 60); pg = ctx.new_page(); t = time.time()
                    try: r = pg.goto(U[i % 3], wait_until="domcontentloaded", timeout=30000); out = f"OPEN {r.status if r else None} {time.time()-t:.1f}s '{pg.title()[:50]}'"
                    except Exception as e: out = f"CUT {time.time()-t:.1f}s {str(e).splitlines()[0][:70]}"
                    P(k, ph, "page", i, out); i += 1
                    try: pg.close()
                    except Exception: pass
                if ph == "looks":
                    try:
                        r = light.evaluate("async u => { try { const r = await fetch(u, {credentials:'include', cache:'no-store'}); const t = await r.text(); return [r.status, t.length, t.slice(0,60)] } catch(e) { return [0, 0, String(e).slice(0,60)] } }", D)
                        N["ok" if r[0] == 200 else "bad"] += 1; LAST[0] = str(r) if r[0] != 200 or not LAST[0] else LAST[0]
                    except Exception as e: N["bad"] += 1; LAST[0] = str(e)[:80]
                time.sleep(1.0)
    except Exception as e: P(k, "browser failed", str(e)[:120])
    finally: p.kill()
th = [threading.Thread(target=run, args=(k, 9500 + n)) for n, k in enumerate(EXE)]; [t.start() for t in th]; [t.join() for t in th]
P("END data looks", dict(N), LAST[0])
