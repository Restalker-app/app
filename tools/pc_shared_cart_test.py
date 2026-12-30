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
        S.clear(); S.update(sold=0, pdp="cut", add="ok", price=455.88, stock=True, qty=0, orders=0, adds=0, pdps=0, log=[], place_fails=0, slow=0.3); S.update(kw)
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
            one = S.get("coprice") or S["price"]; t = one * S["qty"]
            return self.out(page('<h1>Checkout</h1><h2>Shipping address</h2><p>Ship to home</p><h2>Payment</h2><p>Visa ending in 4417</p><div>%s</div><div>SKU: %s</div><div>Qty: %d</div>'
                                 '<div><span>Item Subtotal</span><span>$%.2f</span></div><div><span>Shipping</span><span>FREE</span></div><div><span>Estimated Sales Tax</span><span>$%.2f</span></div><div><span>Order Total</span><span>$%.2f</span></div>'
                                 '<div id="e"></div><button onclick="fetch(\'/place\',{method:\'POST\'}).then(r=>{if(r.ok)location.href=\'/checkout/r/thank-you\';else document.getElementById(\'e\').innerText=\'There was a problem placing your order\'})">Place Your Order</button>' % (NAME, SKU, S["qty"], one if S.get("unit") else t, t * .08, t * 1.08)))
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
                
                if not S["qty"]: return self.out("no", 500)
                S["orders"] += 1; S["sold"] = S.get("sold", 0) + S["qty"]; S["qty"] = 0; return self.out("{}")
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
        reset(**kw); results.clear(); steps.clear(); state["e"] = {}; multibuy._claimed.clear()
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
            state["e"] = est if engine else {}
            if len(results) >= others and (not engine or not est.get("inProgress")) and time.time() - t0 > 1 and Q.empty(): break
            d.wait_for_timeout(60)
        return time.time() - t0, est
    def show(): return [(k, v[0], str(v[1])[:120]) for k, v in results.items()]
    import urllib.request
    NEW = hasattr(multibuy, "NEWS")
    cxu = ssl.create_default_context(); cxu.check_hostname = False; cxu.verify_mode = ssl.CERT_NONE
    def http(path, data=None):
        r = urllib.request.Request("https://127.0.0.1:%d%s" % (PORT, path), data=data, method="POST" if data is not None else "GET")
        try: return urllib.request.urlopen(r, context=cxu, timeout=20).status
        except Exception as e: return getattr(e, "code", 0)
    def tell(what, who, n=1):
        if NEW: time.sleep(0.2); multibuy.news(what, "bestbuy", who, n, mine=False)
    def device(who, start, add_s=0.0, say_it=True, order_after=None, stay=60):
        """a phone / tablet of the same account at the same store, as its own checkout would act there"""
        def f():
            time.sleep(start)
            if NEW: multibuy.INCO[("bestbuy", who)] = time.time() + stay
            if say_it: tell("adding", who)
            time.sleep(add_s); http("/cart/api/v1/addToCart", b"{}")
            if say_it: tell("added", who)
            if order_after is not None:
                time.sleep(order_after); q = S["qty"]
                if q and say_it: tell("pressed", who, q)
                if q and http("/place", b"{}") == 200 and say_it: tell("ordered", who, q)
            if NEW and stay < 60: time.sleep(stay); multibuy.INCO.pop(("bestbuy", who), None)
        threading.Thread(target=f, daemon=True).start()
    def go(*devs, **kw):
        if NEW: multibuy.NEWS.clear(); multibuy.INCO.clear(); multibuy.DEVICES = lambda: 3
        for d in devs: device(**d)
        r = run(engine=False, others=2, secs=60, **kw)
        t_place = next((t for t, m, p in S["log"] if p.startswith("/place")), None); return r[0], (t_place - S["log"][0][0]) if t_place else None
    def st8(): return f"orders {S['orders']} adds {S['adds']} left in cart {S['qty']} {show()}"
    a, b = go(); say("1 PC alone, two browsers: ordered", S["orders"] == 1, f"order pressed after {b if b is None else round(b,1)} s; {st8()}")
    a, b = go(dict(who="phone", start=0.0)); say("2 the phone puts it in first and says so: the PC goes to the checkout and orders", S["orders"] >= 1, f"{b if b is None else round(b,1)} s; {st8()}")
    a, b = go(dict(who="phone", start=0.0, say_it=False)); say("3 both add in the same moment (two in the cart): the order goes through", S["orders"] >= 1, f"{b if b is None else round(b,1)} s; {st8()}")
    a, b = go(dict(who="phone", start=0.0, say_it=False), dict(who="tablet", start=0.05, say_it=False)); say("4 three in the cart: the order goes through", S["orders"] >= 1, f"{b if b is None else round(b,1)} s; {st8()}")
    a, b = go(dict(who="phone", start=0.0, say_it=False), price=None, cap=300.0); say("5 two in the cart, each over the cap: never ordered", S["orders"] == 0, st8())
    a, b = go(dict(who="phone", start=0.0, order_after=1.2)); say("6 the phone's order empties the cart while the PC is on its way: the PC stops by itself, no second purchase is started", S["sold"] <= 3 and S["orders"] >= 1 and S["qty"] == 0, st8() + " pieces %d" % S["sold"])
    a, b = go(dict(who="phone", start=0.0, stay=45), place_fails=9); say("7 the PC's orders fail while the phone is still checking out: the item is NOT taken out from under it", S["qty"] >= 1, st8())
    a, b = go(place_fails=9); say("8 the PC's orders fail and nobody else is there: the cart is left clean", S["qty"] == 0, st8())
    def lost():
        time.sleep(0.0); tell("adding", "phone")
    threading.Thread(target=lost, daemon=True).start() if False else None
    if NEW: multibuy.NEWS.clear()
    def go2():
        if NEW: multibuy.NEWS.clear(); multibuy.INCO.clear(); multibuy.DEVICES = lambda: 3; multibuy.NEWS.append((time.time() + 0.0, "adding", "bestbuy", "phone", 1, ""))
        r = run(engine=False, others=2, secs=60); return r
    go2(); say("9 the phone said it was adding and then died: the PC notices the empty cart, adds it itself and orders", S["orders"] == 1, st8())
    import random
    random.seed(7); worst = 0; ok = 0; R = 14; ts = []
    for i in range(R):
        ds = [dict(who=w2, start=random.random() * 2.2, add_s=random.random() * .6, order_after=random.choice([None, random.random() * 3]), say_it=random.random() < .85, stay=random.choice([4, 60])) for w2 in ("phone", "tablet") if random.random() < .85]
        a, b = go(*ds, place_fails=random.choice([0, 0, 1])); time.sleep(.5); got = S.get("sold", 0); ok += S["orders"] >= 1; worst = max(worst, got); ts.append(got)
    say("10 %d rounds with random timing, lost news, failed orders: always bought, never more than 3 pieces" % R, ok == R and worst <= 3, f"bought {ok}/{R}, pieces {ts}")
    a, b = go(dict(who="phone", start=0.0, say_it=False), dict(who="tablet", start=0.02, say_it=False), unit=True); say("11 two pieces or more, the checkout shows the price of ONE: the order goes through", S["orders"] >= 1 and S.get("sold", 0) >= 2, f"{b if b is None else round(b,1)} s; {st8()}")
    a, b = go(dict(who="phone", start=0.0, say_it=False), unit=True, coprice=700.0); say("12 ... and that one price over the cap: never ordered (half of it would pass)", S["orders"] == 0, st8())
    a, b = go(dict(who="phone", start=0.0, say_it=False), coprice=700.0); say("13 ... the same with the sum shown: never ordered", S["orders"] == 0, st8())
    for w in ws: w.q.put(None)
    ctx.close()
print("ALL PASS" if all(out) else "SOME FAILED", f"{sum(out)}/{len(out)}"); os._exit(0 if all(out) else 1)
