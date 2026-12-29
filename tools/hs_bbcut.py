"""Best Buy cuts a browser off after a number of product pages: is it the browser or the address, which pages still open, and when does it end? Public pages only, nothing pressed."""
import sys, os, time, subprocess, tempfile
from playwright.sync_api import sync_playwright
W = tempfile.mkdtemp(); T0 = time.time(); P = lambda *a: print("ROW", f"{time.time()-T0:6.0f}s", *a, flush=True); GAP = float(sys.argv[1]); 
EXE = {"chrome": r"C:\Program Files\Google\Chrome\Application\chrome.exe", "edge": r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"}
B = "https://www.bestbuy.com/"; U = [B + "product/wizards-of-the-coast-magic-the-gathering-reality-fracture-secret-lair-bundle/JJ8VP7ZRRC", B + "product/x/JJ8VP74ST6", B + "product/x/JJ8VP74PFT", B + "product/x/JJ8VP754WC"]
D = B + "api/3.0/priceBlocks?skus=6697212,6697164,6686925,13164547"; port = [9600]
class Br:
    def __init__(s, pw, k, prof):
        port[0] += 1; s.p = subprocess.Popen([EXE[k], f"--remote-debugging-port={port[0]}", f"--user-data-dir={os.path.join(W, prof)}", "--no-first-run", "--no-default-browser-check", "--mute-audio", "--window-size=1280,900", "--window-position=-32000,-32000", "about:blank"]); s.n = 0
        for _ in range(40):
            try: s.ctx = pw.chromium.connect_over_cdp(f"http://127.0.0.1:{port[0]}", timeout=30000).contexts[0]; break
            except Exception: time.sleep(1)
    def open(s, u):
        pg = s.ctx.new_page(); t = time.time()
        try: r = pg.goto(u, wait_until="domcontentloaded", timeout=30000); o = (True, f"OPEN {r.status if r else None} {time.time()-t:.1f}s '{pg.title()[:40]}'")
        except Exception as e: o = (False, f"CUT {time.time()-t:.1f}s {str(e).splitlines()[0][:50]}")
        try: pg.close()
        except Exception: pass
        return o
    def data(s):
        pg = s.ctx.new_page()
        try: pg.goto(B + "robots.txt", wait_until="domcontentloaded", timeout=20000); return str(pg.evaluate("async u => { try { const r = await fetch(u, {credentials:'include', cache:'no-store'}); return [r.status, (await r.text()).length] } catch(e) { return String(e).slice(0,60) } }", D))
        except Exception as e: return "CUT " + str(e).splitlines()[0][:60]
        finally: pg.close()
with sync_playwright() as pw:
    e = Br(pw, "edge", "e1"); n = 0
    while n < 60:
        ok, o = e.open(U[n % 4]); n += 1
        if not ok or n % 5 == 1: P("edge page", n, o)
        if not ok: break
        time.sleep(GAP)
    P("CUT AFTER", n - 1, "pages, one every", GAP, "s"); 
    def probe(tag):
        P(tag, "| product:", e.open(U[1])[1]); P(tag, "| cart:", e.open(B + "cart")[1]); P(tag, "| front page:", e.open(B)[1]); P(tag, "| data:", e.data())
    probe("at once"); c = Br(pw, "chrome", "c1"); P("another browser (Chrome), same address | product:", c.open(U[1])[1], "| again:", c.open(U[2])[1]); e2 = Br(pw, "edge", "e2"); P("the same browser with an empty profile | product:", e2.open(U[1])[1], "| again:", e2.open(U[2])[1])
    last = time.time()
    for m in (2.5, 5, 10, 20, 30):
        time.sleep(max(0, m * 60 - (time.time() - last))); last = time.time(); ok, o = e.open(U[1]); P(f"after {m} min without a visit: edge", o, "| Chrome:", c.open(U[2])[1])
        if ok:
            k = 0
            while k < 30 and e.open(U[k % 4])[0]: k += 1; time.sleep(5)
            P("  open again; pages until the next cut:", k); last = time.time()
