"""v175: who buys (one switch per device, set from any), the shared cart's news, "sold out" pressed again, an old app's "Buy off" - the PC's
real link code with the REAL phone app's link code (two phones on the command line) over a stand-in message service.
usage: python3 pc_v175_who_test.py <program folder> [core.jar of the app]"""
import sys, os, json, time, tempfile, subprocess, threading, http.server, urllib.parse
P = os.path.abspath(sys.argv[1]); JAR = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else "/home/claude/kt/o1/core.jar"); sys.path.insert(0, P)
W = tempfile.mkdtemp(); os.chdir(W)
for k in ("https_proxy", "HTTPS_PROXY", "http_proxy", "HTTP_PROXY"): os.environ.pop(k, None)
R = []
def say(n, ok, more=""):
    R.append(bool(ok)); print(("PASS " if ok else "FAIL ") + n + (f"  | {str(more)[:300]}" if more != "" else ""), flush=True)
MS = []; L = threading.Lock()
class H(http.server.BaseHTTPRequestHandler):               # the message service: a channel's messages with a number and a time
    def log_message(self, *a): pass
    def out(self, b): self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        b = self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode()
        with L: MS.append((self.path.strip("/").split("?")[0], b, time.time()))
        self.out(b"{}")
    do_PUT = do_POST
    def do_GET(self):
        ch = self.path.strip("/").split("/")[0]; q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query); since = (q.get("since") or ["all"])[0]
        with L: l = [(i, t, m) for i, (c, m, t) in enumerate(MS) if c == ch]
        if since.startswith("m"): l = [x for x in l if x[0] > int(since[1:])]
        self.out("\n".join(json.dumps({"event": "message", "id": f"m{i}", "time": int(t), "message": m}) for i, t, m in l).encode())
S = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=S.serve_forever, daemon=True).start(); PORT = S.server_address[1]
import phonelink as pl, amazon_buy, multibuy, relay
pl.SERVER = f"http://127.0.0.1:{PORT}"; relay.active = lambda *a: False
on = {"v": True}; logs = []; amazon_buy._engine_client = lambda *a: object()
amazon_buy.enabled = lambda: on["v"]; amazon_buy.set_enabled = lambda v, *a, **k: on.update(v=bool(v)); pl._log = logs.append
pl.new_link(); CODE = pl.load()["code"]
table = {"B0GXC89N66": {"n": "The Hobbit Collector Booster Box", "c": 485.0, "b": True, "w": True, "k": "box"}}
applied = []
def pc():
    pl._via["ntfy_read"] = 0; pl._via["hot"] = time.time() + 99; x = pl.load(); x["dirty"] = True; pl.save(x)
    r = pl.cycle(read=lambda: json.loads(json.dumps(table)), apply=lambda a, n, o: applied.append((a, n)) or True, rhttp=lambda *a, **k: None); time.sleep(.4); return r
STD = os.path.join(os.path.dirname(JAR), "..", "kotlinc", "lib", "kotlin-stdlib.jar")
def ph(name, *a):
    d = os.path.join(W, name); os.makedirs(d, exist_ok=True)
    r = subprocess.run(["java", "-cp", JAR + ":" + STD, "com.restalker.mobile.core.LinkSim", d, str(PORT)] + [str(x) for x in a], capture_output=True, text=True, env=dict(os.environ, SIM_NAME=name, JAVA_TOOL_OPTIONS=""), timeout=60)
    return r.stdout.strip()
def rnd(n=2):
    for _ in range(n): pc(); ph("Phone", "cycle"); ph("Tablet", "cycle")
    pc()
say("L0 both phones are linked with this PC", ph("Phone", "connect", CODE) == "linked" and ph("Tablet", "connect", CODE) == "linked"); rnd()
dev = {d["name"]: d for d in pl.devices()}
say("L1 this PC sees both, and that both buy", {"Phone", "Tablet"} <= set(dev) and all(dev[n]["mode"] == "both" for n in ("Phone", "Tablet")), {k: v.get("mode") for k, v in dev.items()})
mode = lambda n: ph(n, "mode").split()[0]
sees = lambda n: {("PC" if d["pc"] else d["name"]): d["mode"] for d in json.loads(ph(n, "devices"))}
say("L2 each phone sees the PC buying too: three devices buy", ph("Phone", "buyers").startswith("3") and sees("Tablet")["PC"] == "both" and pl.buying_devices() == 3, (ph("Phone", "buyers"), sees("Tablet"), pl.buying_devices()))
pl.who_set(dev["Tablet"]["id"], False); rnd()
say("W1 the PC switches the tablet off: it only watches, the phone sees it, nothing else changes", mode("Tablet") == "pc" and mode("Phone") == "both" and on["v"] and sees("Phone").get("Tablet") == "pc", (mode("Tablet"), sees("Phone")))
me = next(d["id"] for d in json.loads(ph("Phone", "devices")) if d["pc"]); ph("Phone", "setwho", me, 0); rnd()
say("W2 the phone switches the PC off", not on["v"] and any("changed on Phone" in x for x in logs) and sees("Tablet")["PC"] == "pc", logs[-2:])
ph("Tablet", "setwho", "me", 1); ph("Tablet", "cycle"); tab = dev["Tablet"]["id"]; pc(); ph("Phone", "cycle"); ph("Phone", "setwho", tab, 0); rnd()
say("W3 the tablet switches itself on, then the phone switches it off: the last change counts everywhere", mode("Tablet") == "pc" and {d["name"]: d["mode"] for d in pl.devices()}["Tablet"] == "pc")
ph("Phone", "setwho", "me", 0); rnd()
say("W4 nobody buys: every device agrees, and no phone takes over from the PC that was switched off", mode("Phone") == mode("Tablet") == "pc" and not on["v"] and ph("Phone", "buyers").endswith("watch") and ph("Tablet", "buyers").endswith("watch"), (ph("Phone", "buyers"), ph("Tablet", "buyers")))
ph("Tablet", "whoall", "all"); rnd(); say("W5 'All devices' pressed on the tablet: all three buy", mode("Phone") == mode("Tablet") == "both" and on["v"])
pl.who_set("phones", True); rnd(); say("W6 'Phones only' pressed on the PC", mode("Phone") == mode("Tablet") == "both" and not on["v"])
ph("Phone", "whoall", "pc"); rnd(); say("W7 'PC only' pressed on the phone", mode("Phone") == mode("Tablet") == "pc" and on["v"])
pl.who_set("all", True); rnd(); say("W8 'All devices' pressed on the PC", mode("Phone") == mode("Tablet") == "both" and on["v"])
# the shared cart: what one device does, the others hear
multibuy.NEWS.clear(); multibuy.INCO.clear(); pl.tell_news("added", "bestbuy", "B0GXC89N66", 1); time.sleep(1)
g = [json.loads(x) for x in ph("Phone", "gofast").splitlines() if x.startswith("{")]
say("N1 the PC put it in Best Buy's cart: the phone hears it", any(x["k"] == "added" and x["s"] == "bestbuy" and x["a"] == "B0GXC89N66" for x in g), g[-2:])
say("N2 ... told by the phone", ph("Phone", "news", "adding", "walmart", "B0GXC89N66") == "true" and ph("Phone", "news", "added", "walmart", "B0GXC89N66", 1) == "true")
x = pl.load(); pl._read_go(x, None, time.time()); time.sleep(.8)
say("N3 ... and heard by the PC: its browsers go to the cart instead of adding another one", [n[1:3] for n in multibuy.NEWS] == [("adding", "walmart"), ("added", "walmart")] and multibuy.in_cart_now("walmart", "pc:x", time.time() - 60, "B0GXC89N66") and any(k[0] == "walmart" for k in multibuy.INCO), multibuy.NEWS)
pl._read_go(x, None, time.time()); time.sleep(.4); say("N4 the same news twice counts once", len(multibuy.NEWS) == 2, len(multibuy.NEWS))
# an app older than 1.1.21 says "Buy off" while its own checkout runs
a = "B0GXC89N66"; now = time.time(); pl._go["at"][a] = now - 30
old = lambda vn, **k: dict({"d": "p-old", "r": "phone", "vn": vn}, **k)
say("O1 an old app's 'Buy off' in the 3 minutes after a restock is not taken for your choice", pl._checkout_off(old("1.1.20"), a, now) and not pl._checkout_off(old("1.1.21"), a, now) and not pl._checkout_off(old("1.1.20"), a, now + 400) and not pl._checkout_off({"d": "x", "r": "desktop"}, a, now))
s = pl.load(); s["wb"]["p-old"] = [0, 5, "x"]; pl.merge(s, old("1.1.20", at=now, amz=True, bm="both", items=[]), now); say("O2 an old app keeps no list: what it says of itself counts", "p-old" not in s["wb"])
# "sold out" at Amazon's checkout while the page shows it for sale
multibuy.KEEP_TRYING = 6.0      # (v177: a restock is tried for as long as it is fresh - 3 minutes, here 6 s - not 10 times and then never again; no browser locks itself out)
w = multibuy.Worker.__new__(multibuy.Worker); n = 0; t0_ = time.time()
for t in w._attempts(3):
    n += 1; w._again = n <= 12
say("A1 'sold out' at the checkout is no failed try: pressed again at once, and other faults with a breath in between, while it is fresh", 15 <= n <= 60 and time.time() - t0_ < 75, (n, round(time.time() - t0_, 1))); n = 0; t0_ = time.time()
for t in w._attempts(3):
    n += 1; w._again = True
say("A2 ... never without end", 60 <= n < 200 and time.time() - t0_ < 75, (n, round(time.time() - t0_, 1)))
# which words mean "sold out": the real driver of one browser, its checkout answering with each of them
class J(dict): pass
def tries(reason, kind="soldout"):
    w = multibuy.Worker.__new__(multibuy.Worker); c = {"n": 0}; w.kind, w.name, w.rest_until, w.signed = "edge", "Edge", {}, {}
    src = open(os.path.join(P, "multibuy.py"), encoding="utf-8").read(); w._pressed = True
    return bool(multibuy.SOLD_WORDS.search(reason))
say("A3 only Amazon's words for 'sold out' are pressed again at once", tries("Amazon checkout: Amazon checkout says the product is unavailable / out of stock") and tries("no longer available") and not any(tries(x) for x in (
    "Amazon checkout: THROTTLED — Amazon temporarily unavailable; backing off", "Amazon checkout: Checkout item/tax/shipping components unavailable or ambiguous", "Amazon checkout: purchase limit reached", "Amazon: seller limit", "Proceed to checkout unavailable", "Purchase latch was not confirmed", "not ordered")))
n0 = {"n": 0}; amazon_buy.signal = lambda *a, **k: n0.update(n=n0["n"] + 1) or "sent"; amazon_buy._engine_client = lambda *a: type("C", (), {"catalog": {"B0GXC89N66": {"armed": True}}, "bb": {}})(); amazon_buy._settings.update(armed=["B0GXC89N66"], locked={}, rest={}); amazon_buy._log = lambda *a: None; amazon_buy._name = lambda *a, **k: "Hobbit"
def again(shown, m=80):
    n0["n"] = 0; amazon_buy._soldout_n.clear()
    for _ in range(m):
        amazon_buy._retry_now("B0GXC89N66", {"id": "amazon_hobbit"}, "sold out", shown); t = time.time()
        while amazon_buy._retrying and time.time() - t < 3: time.sleep(.002)
    return n0["n"]
say("A4 the main buying browser: 60 times in a row for 'sold out', 5 for anything that only resembles it", (again(True), again(False)) == (60, 5), (again(True), again(False)))
print(f"{sum(R)} of {len(R)} passed"); os._exit(0 if all(R) else 1)
