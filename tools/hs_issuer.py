"""Can the program itself see that a filter sits in between, and its name? (who signed the page's certificate)"""
import sys, os, time, subprocess, tempfile
W = tempfile.mkdtemp(); px = subprocess.Popen([sys.executable, "-c", "from mitmproxy.tools.main import mitmdump; mitmdump()", "-q", "-p", "8899"]); time.sleep(8)
from playwright.sync_api import sync_playwright
CH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
with sync_playwright() as pw:
    for i, f in enumerate((False, True)):
        p = subprocess.Popen([CH, f"--remote-debugging-port={9600+i}", f"--user-data-dir={os.path.join(W, str(i))}", "--no-first-run"] + (["--proxy-server=127.0.0.1:8899", "--ignore-certificate-errors"] if f else []) + ["about:blank"]); time.sleep(5)
        ctx = pw.chromium.connect_over_cdp(f"http://127.0.0.1:{9600+i}").contexts[0]; pg = ctx.new_page()
        for u in ("https://www.target.com/robots.txt", "https://www.gamestop.com/robots.txt", "https://www.hotstock.io/us", "https://www.bestbuy.com/robots.txt"):
            try: r = pg.goto(u, timeout=20000); print("ROW filter", f, u[12:28], r.status, "| signed by:", (r.security_details() or {}).get("issuer"), flush=True)
            except Exception as e: print("ROW filter", f, u[12:28], "ERR", str(e)[:90], flush=True)
        p.kill()
px.kill()
