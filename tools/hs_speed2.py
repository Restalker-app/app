"""What makes Amazon's product page slow when five browsers open it at the same moment: Windows priority, other work on the PC, pictures/ads, an https filter. Public page, nothing pressed."""
import sys, os, time, subprocess, tempfile, threading, statistics as st, psutil
W = tempfile.mkdtemp(); px = subprocess.Popen([sys.executable, "-c", "from mitmproxy.tools.main import mitmdump; mitmdump()", "-q", "-p", "8899"]); time.sleep(8)
CH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"; U = "https://www.amazon.com/dp/B0GXC89N66"
from playwright.sync_api import sync_playwright
JS = "() => !!document.querySelector('#availability, #outOfStock, #buybox, #add-to-cart-button, #buy-now-button')"
LIGHT = ["*.jpg*", "*.jpeg*", "*.png*", "*.gif*", "*.webp*", "*.mp4*", "*.m3u8*", "*.woff*", "*.svg*", "*fls-na.amazon.com*", "*unagi*", "*amazon-adsystem.com*", "*aax-*", "*media-amazon.com/images/S/apesafeframe*"]
def one(port, c, go, out, rounds):
    p = subprocess.Popen([CH, f"--remote-debugging-port={port}", f"--user-data-dir={os.path.join(W, str(port))}", "--no-first-run", "--window-position=-32000,-32000", "--disable-renderer-backgrounding", "--disable-background-timer-throttling", "--disable-backgrounding-occluded-windows"] + (["--proxy-server=127.0.0.1:8899", "--ignore-certificate-errors"] if c["filter"] else []) + ["about:blank"])
    time.sleep(6)
    def prio():
        try:
            for k in [psutil.Process(p.pid)] + psutil.Process(p.pid).children(recursive=True): k.nice(psutil.IDLE_PRIORITY_CLASS)
        except Exception: pass
    try:
        with sync_playwright() as pw:
            ctx = pw.chromium.connect_over_cdp(f"http://127.0.0.1:{port}", timeout=60000).contexts[0]; pg = ctx.new_page(); pg.goto("https://www.amazon.com/robots.txt")
            if c["light"]:
                cd = ctx.new_cdp_session(pg); cd.send("Network.enable"); cd.send("Network.setBlockedURLs", {"urls": LIGHT})
            for r in range(rounds):
                if c["idle"]: prio()
                go.wait(); t = time.time()
                try:
                    pg.goto(U, wait_until="commit", timeout=40000); a = time.time() - t; pg.wait_for_function(JS, timeout=40000, polling=50); b = time.time() - t
                    pg.wait_for_function("() => document.readyState !== 'loading'", timeout=40000, polling=50); out.append((a, b, time.time() - t, pg.evaluate("() => document.title")[:30]))
                except Exception as e: out.append((None, None, None, (pg.title() or str(e))[:60]))
                pg.goto("https://www.amazon.com/robots.txt"); go.wait()
    finally: p.kill()
port = 9700; m = lambda v: round(st.median(v), 2) if v else None
C = [("as on a plain PC", {}), ("lowest priority", dict(idle=1)), ("lowest priority + a busy PC", dict(idle=1, busy=1)), ("normal priority + a busy PC", dict(busy=1)), ("no pictures/ads", dict(light=1)), ("filter", dict(filter=1)), ("filter + no pictures/ads", dict(filter=1, light=1)), ("filter + lowest + busy", dict(filter=1, idle=1, busy=1)), ("filter + busy + no pictures/ads", dict(filter=1, busy=1, light=1))]
for name, c in C:
    c = {**dict(idle=0, busy=0, light=0, filter=0), **c}; out = []; go = threading.Barrier(5)
    B = [subprocess.Popen([sys.executable, "-c", "while 1: pass"]) for _ in range(3 if c["busy"] else 0)]
    th = [threading.Thread(target=one, args=(port + i, c, go, out, 6)) for i in range(5)]; port += 10
    [t.start() for t in th]; [t.join(300) for t in th]; [x.kill() for x in B]
    ok = [x for x in out if x[1]]; bad = [x[3] for x in out if not x[1]]
    print("ROW", f"{name:34s}", "first answer", m([x[0] for x in ok]), "| buy box", m([x[1] for x in ok]), "| page read", m([x[2] for x in ok]), "| slowest", round(max(x[2] for x in ok), 1) if ok else None, "| ok", len(ok), "of", len(out), bad[:2], flush=True)
px.kill()
