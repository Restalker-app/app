"""v174: a Best Buy restock with THREE buying browsers at once - the buying browser (the real extension) and two of the others (multibuy) -
against a stand-in Best Buy with ONE cart for the account. The product page is cut (as the real store does); its add request answers.
Expected: all start at the same moment, ONE adds, ONE order. usage: python3 pc_bestbuy_race_test.py <program folder>"""
import sys, os, time, ssl, json, threading, tempfile, http.server, socketserver, queue
PROG = os.path.abspath(sys.argv[1])
SKU = "6678107"; NAME = "Magic: The Gathering - The Hobbit Collector Booster Box (12 Packs)"; URL = "https://www.bestbuy.com/product/the-hobbit-collector-booster-box/JJ8VP7KQJ9/sku/" + SKU
S = {}
L = threading.RLock()
def reset(**kw):
    with L:
        S.clear(); S.update(pdp="cut", add="ok", price=455.88, stock=True, qty=0, orders=0, adds=0, pdps=0, log=[], place_fails=0, slow=0.3); S.update(kw)
def page(body, title="Best Buy"): return "<!doctype html><html><head><meta charset='utf-8'><title>%s</title></head><body><header>Hi, Alex</header><main>%s</main></body></html>" % (title, body)
class H(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"
    def log_message(self, *a): pass
    def out(self, text, code=200, ct="text/html; charset=utf-8"):
        b = text.encode(); self.send_response(code); self.send_header("Content-Type", ct); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        p = self.path.split("?")[0]
        with L: S["log"].append((time.time(), "GET", p)) if not p.startswith("/favicon") else None
        if p.startswith("/product/"):
            S["pdps"] += 1
            if S["pdp"] == "cut":
                self.connection.close(); return
            btn = '<button data-testid="pdp-add-to-cart" onclick="fetch(\'/pageadd\',{method:\'POST\'}).then(()=>{document.getElementById(\'r\').innerHTML=\'<h2>Added to cart</h2><button>Go to cart</button>\'})">Add to cart</button>' if S["stock"] else '<button disabled>Sold Out</button>'
            return self.out(page('<h1>%s</h1><div>SKU: %s</div><div data-testid="price-block" aria-label="Your price for this item is $%.2f">$%.2f</div>%s<div id="r"></div>' % (NAME, SKU, S["price"], S["price"], btn), NAME))
        if p == "/cart":
            time.sleep(S["slow"])
            if not S["qty"]: return self.out(page("<h1>Your cart is empty</h1>"))
            return self.out(page('<section><div class="line"><a href="%s"><img src="/x.jpg" alt="box"></a><a href="%s">%s</a><div>$%.2f</div><div>Qty %d</div><button onclick="fetch(\'/remove\',{method:\'POST\'}).then(()=>location.reload())">Remove</button></div></section>'
                                 '<div><span>Subtotal</span> <span>$%.2f</span></div><button onclick="location.href=\'/checkout/r/fast-track\'">Checkout</button>' % (URL, URL, NAME, S["price"] * S["qty"], S["qty"], S["price"] * S["qty"])))
        if p.startswith("/checkout/r/thank-you"):
            return self.out(page("<h1>Thank you for your order</h1><div>Order number: BBY01-806%09d</div>" % S["orders"]))
        if p.startswith("/checkout"):
            time.sleep(S["slow"])
            if not S["qty"]: return self.out(page("<h1>Your cart is empty</h1>"))
            t = S["price"] * S["qty"]
            return self.out(page('<h1>Checkout</h1><h2>Shipping address</h2><p>Ship to home</p><h2>Payment</h2><p>Visa ending in 4417</p><div>%s</div><div>SKU: %s</div><div>Qty: %d</div>'
                                 '<div><span>Item Subtotal</span><span>$%.2f</span></div><div><span>Shipping</span><span>FREE</span></div><div><span>Estimated Sales Tax</span><span>$%.2f</span></div><div><span>Order Total</span><span>$%.2f</span></div>'
                                 '<div id="e"></div><button onclick="fetch(\'/place\',{method:\'POST\'}).then(r=>{if(r.ok)location.href=\'/checkout/r/thank-you\';else document.getElementById(\'e\').innerText=\'There was a problem placing your order\'})">Place Your Order</button>' % (NAME, SKU, S["qty"], t, t * .08, t * 1.08)))
        self.out("User-agent: *", ct="text/plain") if p == "/robots.txt" else self.out(page("<h1>Best Buy</h1>"))
    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0); body = self.rfile.read(n).decode()
        p = self.path.split("?")[0]
        with L:
            S["log"].append((time.time(), "POST", p + " " + body[:80]))
            if p == "/cart/api/v1/addToCart":
                time.sleep(0.2)
                if S["add"] == "cut": self.connection.close(); return
                if S["add"] == "403": return self.out("", 403)
                if S["add"] == "soldout": return self.out('{"errorSummaries":[{"errorCode":"ITEM_NOT_SELLABLE","message":"This item is not sellable"}]}', 400, "application/json")
                S["qty"] += 1; S["adds"] += 1
                return self.out(json.dumps({"cartCount": S["qty"], "summaryItems": [{"skuId": SKU, "quantity": S["qty"], "price": S["price"]}]}), ct="application/json")
            if p == "/pageadd": S["qty"] += 1; S["adds"] += 1; return self.out("{}")
            if p == "/remove": S["qty"] = 0; S["log"].append((time.time(), "REMOVED", "")); return self.out("{}")
            if p == "/place":
                if S["place_fails"] > 0: S["place_fails"] -= 1; return self.out("no", 500)
                S["orders"] += 1; S["qty"] = 0; return self.out("{}")
        self.out("{}")
class TS(socketserver.ThreadingMixIn, http.server.HTTPServer): daemon_threads = True
srv = TS(("127.0.0.1", 0), H)
cx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); C = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cert"); cx.load_cert_chain(os.path.join(C, "cert.pem"), os.path.join(C, "key.pem"))
srv.socket = cx.wrap_socket(srv.socket, server_side=True); PORT = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
EXE = "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"
ARGS = ["--ignore-certificate-errors", "--no-proxy-server", "--host-resolver-rules=MAP www.bestbuy.com 127.0.0.1:%d" % PORT]
os.environ["RK_BUYER_EXE"] = EXE; os.environ["RK_EXTRA_BUYER_ARGS"] = json.dumps(ARGS)
for k in ("https_proxy", "HTTPS_PROXY", "http_proxy", "HTTP_PROXY"): os.environ.pop(k, None)
sys.path.insert(0, PROG); os.chdir(tempfile.mkdtemp())
import multibuy, amazon_buy as ab
out = []
def say(n, ok, more=""):
    out.append(bool(ok)); print(("PASS " if ok else "FAIL ") + n + (("  | " + str(more)[:420]) if more else ""), flush=True)
steps, results = [], {}
Q = queue.Queue()
def cmd(c, timeout=5.0):                                   # (the engine lives in the main thread's browser)
    box = queue.Queue(); Q.put((c, box))
    try: return box.get(timeout=timeout + 5)
    except queue.Empty: return {"ok": False, "reason": "no answer"}
multibuy._cmd = cmd
multibuy._log = lambda m: None
multibuy._note = lambda kind, key, s=None, **kw: steps.append((time.time(), kind, s or kw))
state = {"e": {}}
multibuy.STILL = lambda key: {"wanted": True, "purchased": bool(state["e"].get("purchased")), "attempted": bool(state["e"].get("attempted")), "submissionPending": bool(state["e"].get("submissionPending")), "locked": False}
multibuy._relay_claim = lambda a: None
multibuy._lock_asin = lambda job: None
ab._engine_client = lambda: None
multibuy.Worker._account = lambda self, store: None
multibuy.Worker._profile = lambda self: self.__dict__.setdefault("_pf", tempfile.mkdtemp(prefix="rkbb"))
def _buy(self, job):
    t0 = time.time()
    try: results[self.name] = ("ok", self._try(job), t0, time.time())
    except multibuy.Stop as s: results[self.name] = (s.kind, str(s), t0, time.time())
    except Exception as e: results[self.name] = ("error", repr(e)[:300], t0, time.time())
multibuy.Worker._buy = _buy
from playwright.sync_api import sync_playwright
import re
with sync_playwright() as pw:
    ext = os.path.join(PROG, "buyer_engine")
    ctx = pw.chromium.launch_persistent_context(tempfile.mkdtemp(), headless=False, executable_path=EXE, args=["--headless=new", "--no-sandbox", f"--disable-extensions-except={ext}", f"--load-extension={ext}"] + ARGS)
    sw = ctx.service_workers[0] if ctx.service_workers else ctx.wait_for_event("serviceworker")
    d = ctx.new_page(); d.goto("chrome-extension://" + sw.url.split("/")[2] + "/dashboard.html"); d.wait_for_timeout(1500)
    def ev(js, a=None): return (ctx.service_workers[0] if ctx.service_workers else sw).evaluate(js, a)
    ws = []
    for n in ("Chrome", "Edge"):
        w = multibuy.Worker("chromium"); w.name = n; w.kind = n; ws.append(w)
    t = time.time()
    while time.time() - t < 60 and any(w.ctx is None for w in ws): d.wait_for_timeout(200)
    def run(engine=True, others=2, secs=90, price=455.88, cap=460.0, **kw):
        reset(**kw); results.clear(); steps.clear(); state["e"] = {}; multibuy.unlock("t1"); multibuy._claimed.clear()
        ev("""async ([k, u, n, s, cap]) => { await chrome.storage.local.remove('bb:' + k); RestalkerShops.cartUnlock('bestbuy', RestalkerShops.cartHolder && RestalkerShops.cartHolder('bestbuy'));
          await RestalkerBestBuy.command({type: 'BB_SET', key: k, url: u, name: n, sku: s, cap, tokens: ['hobbit', 'collector booster box'], group: 'g1'}); await RestalkerBestBuy.command({type: 'BB_GLOBAL', live: true}); return await RestalkerBestBuy.command({type: 'BB_ARM', key: k}); }""",
           ["t1", URL, NAME, SKU, cap])
        t0 = time.time()
        if engine: ev("([k, p]) => { RestalkerBestBuy.onRestock({key: k, price: p}); }", ["t1", price])
        for w in ws[:others]:
            with multibuy._lock: w.pending["t1"] = 1
            w.q.put({"key": "t1", "store": "bestbuy", "url": URL, "cap": cap, "name": NAME, "sku": SKU, "tokens": ["hobbit", "collector booster box"], "forbid": [], "group": "g1", "detected": time.time(), "price": price})
        est = {}
        while time.time() - t0 < secs:
            try:
                while True:
                    c, box = Q.get_nowait(); box.put(ev("c => RestalkerShops.command(c)", c) or {})
            except queue.Empty: pass
            est = ev("async k => (await RestalkerBestBuy.snapshot()).find(x => x.key === k)", "t1") or {}
            state["e"] = est
            if len(results) >= others and (not engine or not est.get("inProgress")) and time.time() - t0 > 1 and Q.empty(): break
            d.wait_for_timeout(60)
        return time.time() - t0, est
    def show(): return [(k, v[0], str(v[1])[:120]) for k, v in results.items()]
    took, e = run()
    starts = [s[0] for s in steps if "opening" in str(s[2]) or "adding" in str(s[2]) or "ready" in str(s[2])]
    say("1 product page cut, three browsers: exactly ONE order", S["orders"] == 1, f"{took:.1f} s, engine {e.get('status')}, others {show()}")
    say("2 ONE browser added it (the cart never held two)", S["adds"] == 1, S["adds"])
    say("3 the refused product page was not opened at all", S["pdps"] == 0, S["pdps"])
    took, e = run(place_fails=1)
    if S['orders'] != 1: print('   LOG', [(round(a - S['log'][0][0], 2), b, c[:60]) for a, b, c in S['log']], [(k, str(x)[:70]) for _, k, x in steps])
    say("4 the first Place order fails: another browser, already at the checkout, orders at once - one order", S["orders"] == 1, f"{took:.1f} s, engine {e.get('status')}, others {show()}, adds {S['adds']}")
    took, e = run(engine=False, others=1)
    say("5 one of the other browsers alone buys it", S["orders"] == 1 and results["Chrome"][0] == "ok", f"{took:.1f} s {show()}")
    took, e = run(others=0)
    say("6 the buying browser alone buys it", S["orders"] == 1 and e.get("purchased"), f"{took:.1f} s {e.get('status')}")
    took, e = run(add="403", pdp="ok")
    say("7 the request refused, the page works: bought by the product page (the way of v173 stays)", S["orders"] == 1 and S["pdps"] >= 1, f"{took:.1f} s {e.get('status')} {show()} adds {S['adds']}")
    took, e = run(add="soldout")
    say("8 Best Buy itself says no: sold out, nothing added, nothing ordered", S["orders"] == 0 and S["adds"] == 0 and "sold out" in str(e.get("status")).lower(), f"{took:.1f} s {e.get('status')} {show()}")
    took, e = run(price=455.88, cap=400.0)
    say("9 a known price over the cap: nothing is added by the request", S["orders"] == 0 and S["adds"] == 0, f"{took:.1f} s {e.get('status')} {show()} adds {S['adds']}")
    reset()
    took, e = run(price=300.0, cap=400.0)
    if S['orders'] or S['qty']: print('   LOG', [(round(a - S['log'][0][0], 2), b, c[:60]) for a, b, c in S['log']], [(k, str(x)[:70]) for _, k, x in steps])
    say("10 the store's real price is over the cap (the reading was old): not ordered, and out of the cart again", S["orders"] == 0 and S["qty"] == 0, f"{took:.1f} s {e.get('status')} {show()} qty {S['qty']}")
    took, e = run(price=None)
    say("11 a tracker's alert without a price: bought, the cart's price decides", S["orders"] == 1, f"{took:.1f} s {e.get('status')} {show()}")
    took, e = run(add="cut", secs=100)
    say("12 request AND page both cut: no order, a plain reason", S["orders"] == 0, f"{took:.1f} s {e.get('status')} {show()}")
    for w in ws: w.q.put(None)
    ctx.close()
print("ALL PASS" if all(out) else "SOME FAILED", f"{sum(out)}/{len(out)}"); os._exit(0 if all(out) else 1)
