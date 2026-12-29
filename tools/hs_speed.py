"""How long until Amazon's product page shows its buy box: 1 browser / 5 at the same moment, plain / through an https-opening filter. Public page, nothing pressed."""
import sys, os, time, subprocess, tempfile, threading, statistics as st
W = tempfile.mkdtemp(); px = subprocess.Popen([sys.executable, "-c", "from mitmproxy.tools.main import mitmdump; mitmdump()", "-q", "-p", "8899"]); time.sleep(8)
CH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"; U = "https://www.amazon.com/dp/B0GXC89N66"
from playwright.sync_api import sync_playwright
JS = "() => !!document.querySelector('#availability, #outOfStock, #buybox, #add-to-cart-button, #buy-now-button')"
print("ROW cores", os.cpu_count(), flush=True)
def one(port, filt, go, out, rounds):
    p = subprocess.Popen([CH, f"--remote-debugging-port={port}", f"--user-data-dir={os.path.join(W, str(port))}", "--no-first-run", "--window-position=-32000,-32000", "--disable-renderer-backgrounding", "--disable-background-timer-throttling"] + (["--proxy-server=127.0.0.1:8899", "--ignore-certificate-errors"] if filt else []) + ["about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(6)
    try:
        with sync_playwright() as pw:
            ctx = pw.chromium.connect_over_cdp(f"http://127.0.0.1:{port}", timeout=60000).contexts[0]; pg = ctx.new_page(); pg.goto("https://www.amazon.com/robots.txt")
            for r in range(rounds):
                go.wait(); t = time.time()
                try:
                    pg.goto(U, wait_until="commit", timeout=40000); a = time.time() - t; pg.wait_for_function(JS, timeout=40000, polling=50); out.append((a, time.time() - t, pg.evaluate("() => document.title")[:30]))
                except Exception as e: out.append((None, None, str(e)[:60]))
                pg.goto("https://www.amazon.com/robots.txt"); go.wait()
    finally: p.kill()
port = 9700
for filt in (False, True):
    for n in (1, 5):
        out = []; go = threading.Barrier(n); th = [threading.Thread(target=one, args=(port + i, filt, go, out, 5)) for i in range(n)]; port += 10
        [t.start() for t in th]; [t.join(240) for t in th]
        ok = sorted(b for a, b, _ in out if b); c = sorted(a for a, b, _ in out if a)
        print("ROW", "filter" if filt else "plain ", n, "browser(s): first answer median", round(st.median(c), 2) if c else None, "s | buy box shown median", round(st.median(ok), 2) if ok else None, "s, slowest", round(ok[-1], 2) if ok else None, "|", len(ok), "of", len(out), "|", out[0][2] if out else "", flush=True)
px.kill()
