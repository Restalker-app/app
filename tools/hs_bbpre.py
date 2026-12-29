"""Best Buy pre-orders: what does the page show when the data says SEE_DETAILS, and does Best Buy's own add-to-cart request take such an item? Anonymous visitor, nothing bought, the cart is emptied again."""
import sys, os, time, subprocess, tempfile, json, re
from playwright.sync_api import sync_playwright
O = "https://www.bestbuy.com"; ADD = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cand", "bb_add.js"), encoding="utf-8").read()
C = [("6697164", "Booster Box SEE_DETAILS", "JJ8VP74PFT"), ("6697224", "Merfolk SEE_DETAILS", "JJ8VP754HR"), ("6686925", "Star Trek pack SEE_DETAILS", None), ("13164547", "Hobbit gift bundle SEE_DETAILS", None), ("6697212", "Collector Box COMING_SOON", "JJ8VP74ST6"), ("6697231", "Seal COMING_SOON", "JJ8VP754WK")]
p = subprocess.Popen([r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", "--remote-debugging-port=9555", f"--user-data-dir={tempfile.mkdtemp()}", "--no-first-run", "--window-size=1280,900", "about:blank"]); time.sleep(8)
B = r"""() => { const v = e => { const r = e.getBoundingClientRect(); return r.width > 20 && r.height > 10 }; const rx = /add to cart|pre-?order|sold out|coming soon|see details|unavailable|notify|sign in|check stores|pickup|invite|get in line|find a store/i;
 return {title: document.title.slice(0, 90), h1: (document.querySelector('h1') || {}).innerText, buttons: [...document.querySelectorAll('button,a[role=button],[data-button-state]')].filter(v).map(b => (b.innerText || b.getAttribute('aria-label') || '').trim().replace(/\s+/g, ' ').slice(0, 50) + (b.disabled ? ' (greyed)' : '') + (b.getAttribute('data-button-state') ? ' [' + b.getAttribute('data-button-state') + ']' : '')).filter(t => rx.test(t) || /\[/.test(t)).slice(0, 12), price: (document.body.innerText.match(/\$\d[\d,]*\.\d\d/) || [])[0], says: (document.body.innerText.match(/[^.\n]*(pre-?order|release date|coming soon|sold out|sign in|members|limit)[^.\n]*/ig) || []).slice(0, 8).map(x => x.trim().slice(0, 110))} }"""
with sync_playwright() as pw:
    ctx = pw.chromium.connect_over_cdp("http://127.0.0.1:9555").contexts[0]; pg = ctx.new_page(); pg.goto(O + "/robots.txt", wait_until="domcontentloaded")
    for sku, n, code in C:
        try: a = pg.evaluate(ADD, sku); print("ROW ADD", sku, n, "->", json.dumps(a)[:420], flush=True)
        except Exception as e: print("ROW ADD", sku, n, "failed", str(e)[:150], flush=True)
        time.sleep(3)
    for sku, n, code in C:
        q = ctx.new_page(); t = time.time()
        try:
            r = q.goto(O + (f"/product/x/{code}/sku/{sku}" if code else f"/site/{sku}.p?skuId={sku}"), wait_until="domcontentloaded", timeout=30000); q.wait_for_timeout(6000); print("ROW PAGE", sku, n, r.status, json.dumps(q.evaluate(B))[:900], flush=True)
        except Exception as e: print("ROW PAGE", sku, n, "CUT", str(e).splitlines()[0][:90], flush=True)
        q.close(); time.sleep(5)
p.kill()
