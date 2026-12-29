"""Best Buy's waiting line for a pre-order, as an anonymous visitor: press Pre-Order, watch what the page says until the item is in the cart (or not), then take it out again. No checkout, nothing bought."""
import sys, os, time, subprocess, tempfile, json
from playwright.sync_api import sync_playwright
O = "https://www.bestbuy.com"; T0 = time.time(); P = lambda *a: print("ROW", f"{time.time()-T0:5.0f}s", *a, flush=True)
p = subprocess.Popen([r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", "--remote-debugging-port=9555", f"--user-data-dir={tempfile.mkdtemp()}", "--no-first-run", "--window-size=1280,900", "about:blank"]); time.sleep(8)
SEE = r"""() => { const v = e => { const r = e.getBoundingClientRect(); return r.width > 20 && r.height > 10 }; return {url: location.pathname.slice(0, 60), b: [...document.querySelectorAll('button,a')].filter(v).map(b => (b.innerText || '').trim().replace(/\s+/g, ' ')).filter(t => /pre-?order|add to cart|please wait|go to cart|in line|wait|continue|sold out|coming soon/i.test(t)).slice(0, 6), d: [...document.querySelectorAll('[role=dialog],[class*=modal],[class*=queue]')].filter(v).map(x => x.innerText.trim().replace(/\s+/g, ' ').slice(0, 260)).slice(0, 2)} }"""
CART = """async () => { try { const r = await fetch('https://www.bestbuy.com/cart/json', {credentials: 'include', headers: {accept: 'application/json'}}); const t = await r.text(); return [r.status, t.slice(0, 300)] } catch (e) { return String(e) } }"""
with sync_playwright() as pw:
    ctx = pw.chromium.connect_over_cdp("http://127.0.0.1:9555").contexts[0]; pg = ctx.new_page()
    pg.on("response", lambda r: P("  net", r.status, r.request.method, r.url[:100]) if "cart/api" in r.url or "queue" in r.url or "addToCart" in r.url else None)
    pg.goto(O + "/product/x/JJ8VP754HR/sku/6697224", wait_until="domcontentloaded", timeout=30000); pg.wait_for_timeout(6000); P("page", json.dumps(pg.evaluate(SEE)))
    b = pg.get_by_role("button", name="Pre-Order", exact=False).first
    try: b.scroll_into_view_if_needed(timeout=5000); b.click(timeout=8000); P("Pre-Order pressed")
    except Exception as e: P("press failed", str(e)[:200])
    last = None; t1 = time.time()
    while time.time() - t1 < 420:
        try: s = json.dumps(pg.evaluate(SEE))
        except Exception as e: s = str(e)[:100]
        if s != last: P(s[:700]); last = s
        if "go to cart" in s.lower() or "added to cart" in s.lower(): break
        pg.wait_for_timeout(2000)
    q = ctx.new_page()
    try: q.goto(O + "/cart", wait_until="domcontentloaded", timeout=30000); q.wait_for_timeout(5000); P("cart page:", q.evaluate("() => document.body.innerText.replace(/\\s+/g,' ').slice(0, 500)"))
    except Exception as e: P("cart page", str(e)[:100])
    try: r = q.get_by_role("button", name="Remove", exact=False).first; r.click(timeout=5000); q.wait_for_timeout(3000); P("taken out again:", q.evaluate("() => document.body.innerText.replace(/\\s+/g,' ').slice(0, 160)"))
    except Exception as e: P("nothing to take out", str(e)[:60])
p.kill()
