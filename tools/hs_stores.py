"""Does a blocker on the PC change what the stores do? Real Chrome on real Windows, public pages only, few loads, nothing bought, nobody signed in.
A plain | B through a filter that opens https (what NordVPN's protection does) without rules | C the same with the public EasyPrivacy rules for these stores"""
import sys, os, time, subprocess, tempfile, re
here = os.path.dirname(os.path.abspath(__file__)); W = tempfile.mkdtemp(); MODE = os.path.join(W, "m"); LOG = os.path.join(W, "blocked.txt"); open(MODE, "w").write("off"); open(LOG, "w").write("")
px = subprocess.Popen([sys.executable, "-c", "from mitmproxy.tools.main import mitmdump; mitmdump()", "-q", "-p", "8899", "-s", os.path.join(here, "hs_block2.py")], env={**os.environ, "RK_MODE": MODE, "RK_LOG": LOG}); time.sleep(8)
CH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
from playwright.sync_api import sync_playwright
P = {"Best Buy": "https://www.bestbuy.com/product/-/6697215", "Walmart": "https://www.walmart.com/search?q=magic+the+gathering+nauctis", "Target": "https://www.target.com/s?searchTerm=magic+the+gathering+nauctis", "GameStop": "https://www.gamestop.com/search/?q=nauctis&lang=default", "Amazon": "https://www.amazon.com/s?k=magic+the+gathering+nauctis"}
CHECK = re.compile(r"robot or human|press (and|&) hold|verify (that )?you|unusual (activity|traffic)|access denied|are you a human|captcha|sorry, you have been blocked|enter the characters", re.I)
def say(*a): print("ROW", *a, flush=True)
with sync_playwright() as pw:
    for rnd in range(4):
        for i, (cfg, mode) in enumerate((("A plain", None), ("B filter, no rules", "off"), ("C filter + rules", "rules"))):
            if mode: open(MODE, "w").write(mode)
            port = 9500 + rnd * 10 + i; a = [CH, f"--remote-debugging-port={port}", f"--user-data-dir={os.path.join(W, f'p{rnd}{i}')}", "--no-first-run", "--no-default-browser-check", "--window-size=1200,900"]
            if mode: a += ["--proxy-server=127.0.0.1:8899", "--ignore-certificate-errors"]
            p = subprocess.Popen(a + ["about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(5)
            try:
                br = pw.chromium.connect_over_cdp(f"http://127.0.0.1:{port}", timeout=60000); ctx = br.contexts[0]
                for s, u in P.items():
                    open(LOG, "w").write(""); pg = ctx.new_page(); t = time.time(); err = ""
                    try: pg.goto(u, wait_until="domcontentloaded", timeout=30000); pg.wait_for_timeout(5000)
                    except Exception as e: err = re.sub(r"\s+", " ", str(e))[:90]
                    try: txt = pg.evaluate("() => (document.body && document.body.innerText || '')"); ti = pg.title()
                    except Exception as e: txt, ti = "", "?"
                    n = len(open(LOG).read().splitlines()); hit = CHECK.search(txt[:6000]) or CHECK.search(ti)
                    say(f"{rnd}|{cfg}|{s}|{'CHECK ' + hit[0] if hit else ('ERROR ' + err if err else 'open')}|{len(txt)} letters|{'names it' if re.search('nauctis', txt, re.I) else 'no product'}|{n} cut|{ti[:50]}")
                    pg.close()
            except Exception as e: say(rnd, cfg, "BROKE", str(e)[:200])
            finally:
                p.kill(); time.sleep(1)
print("CUT", sorted(set(re.sub(r"\?.*", "", x)[:110] for x in open(LOG + ".all").read().splitlines()))[:60], flush=True)
px.kill()
