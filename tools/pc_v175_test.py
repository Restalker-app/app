"""v175: the parts changed on 2026-12-28. usage: pc_v175_test.py <pc folder>"""
import os, re, sys, time, json, calendar
PC = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("RK_PC", ".")); sys.path.insert(0, PC)
N = [0, 0]
def ok(n, c, more=""):
    N[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + n + ("" if c else "  <<< " + str(more)[:400]), flush=True)
os.environ["TZ"] = "America/Los_Angeles"; time.tzset()
import activity as A
T0 = calendar.timegm((2026, 12, 27, 20, 59, 38)); H = "The Hobbit Collector Booster Box"
def run(sign, at, lag, end="soldout", n=4, by="not bought by the other browsers"):
    e = "; ".join(f"{b}: {end} - Amazon: purchase control no longer available ({5+i}.6 s)" for i, b in enumerate(["Chrome", "Edge", "Hidden Chrome", "Firefox"][:n]))
    return {"title": f"CHECKOUT RESULT - Amazon - {H}: {by}", "text": f"CHECKOUT RESULT - Amazon - {H}: {by} - sign: {sign} at {at} UTC; the checkouts of {n} browser(s) started {lag} s later; how each ended: {e}", "kind": "RESULT", "tid": "amazon_hobbit", "product": H}
# ---- the owner's own screen of Dec 27 (his picture): 9 rows -> what is left of them
ev = [dict(run("tracker:your phone", "20:59:18", "0.0"), t=T0 - 7), dict(run("watching closely", "20:59:18", "12.8"), t=T0),
      dict(run("tracker:your phone", "19:39:35", "0.0"), t=T0 - 4790), dict(run("watching closely", "19:39:35", "12.4"), t=T0 - 4771),
      {"kind": "CHECKOUT", "t": T0 - 19, "tid": "amazon_hobbit", "title": f"CHECKOUT STARTED -  - {H}", "text": "", "product": H}]
nt = [{"t": T0 + s, "kind": "restock", "source": "program", "tid": "walmart_star_trek", "price": "379.99", "title": "Walmart - $379.99 - Star Trek Collector Booster Box", "text": "14:19:46 - MSRP $455.88 [not sent: restock messages are off]"} for s in (-4770, 4808, 7524, 16451)]
nt += [{"t": T0 + 123, "kind": "tracker", "source": "trackalacker", "tid": "amazon_hobbit", "price": "455.88", "title": "Amazon - $455.88 - " + H, "text": "tracker (unconfirmed)"}]
pur = [{"t": T0 - 86400 * 30, "product": "Star Trek Collector Booster Box", "store": "Walmart", "price": 369.99, "order": "200012345678901", "by": "Chrome", "tid": "walmart_star_trek", "check": None}]
names = {"amazon_hobbit": (H, "Amazon"), "walmart_star_trek": ("Star Trek Collector Booster Box", "Walmart")}
R = A.build(ev, pur, [], nt, names, state=lambda t: "buy", void=("removed",))
for x in R: print("    ", time.strftime("%m-%d %H:%M:%S", time.localtime(x["t"])), x["group"], "|", x["title"], "|", x["text"])
hob = [x for x in R if "Hobbit" in x["title"]]
ok("A1 the Hobbit restocks of that day: one line each (6 records)", len(hob) == 2, hob)
ok("A2 the line says who saw it, when, how soon the checkout started and why it was not bought", all(re.fullmatch(r"Seen by your phone at \d\d:\d\d:\d\d\. Checkout started within 1 second\. Not bought: sold out before checkout\.", x["text"]) for x in hob), [x["text"] for x in hob])
ok("A3 no browser names, no 'purchase control', no capitals", not any(re.search(r"Chrome|Edge|purchase control|CHECKOUT|not sent|MSRP", x["title"] + x["text"]) for x in R))
ok("A4 a product that is bought already says so", all("you already have one" in x["text"] for x in R if "Star Trek" in x["title"] and x["group"] != "purchase"), R)
# ---- one purchase, written down by every part: one line, one order number
p = [{"t": T0, "product": "Star Trek Beam Me Up Bundle", "store": "GameStop", "price": 99.99, "order": "1234500067", "by": "Edge", "tid": "gs", "check": None}]
e = [{"t": T0 - 80, "kind": "CHECKOUT", "tid": "gs", "title": "CHECKOUT STARTED - $99.99 - Star Trek Beam Me Up Bundle", "text": ""}, {"t": T0 - 11, "kind": "SUBMITTED", "tid": "gs", "title": "ORDER SUBMITTED on GameStop - $99.99 - Star Trek Beam Me Up Bundle", "text": ""},
     {"t": T0 + 1, "kind": "BOUGHT", "tid": "gs", "title": "BOUGHT on GameStop - $99.99 - Star Trek Beam Me Up Bundle", "text": "Order 1234500067 confirmed"}, {"t": T0 + 2, "kind": "MSRP", "tid": "gs", "title": "AT MSRP - GameStop - $99.99 - Star Trek Beam Me Up Bundle", "text": ""}]
R = A.build(e, p, [{"t": T0 + 4, "n": "Star Trek Beam Me Up Bundle", "s": "GameStop", "p": 99.99, "cf": True, "o": "1234500067", "by": "SM-G781V"}], [{"t": T0 - 81, "kind": "restock", "source": "program", "tid": "gs", "price": "99.99", "title": "GameStop - $99.99 - Star Trek Beam Me Up Bundle", "text": ""}], {"gs": ("Star Trek Beam Me Up Bundle", "GameStop")})
ok("B1 one purchase recorded six times = one line", len(R) == 1 and R[0]["group"] == "purchase", R)
ok("B2 its order number is not in the words (the page shows it once, as the link)", "1234500067" not in R[0]["title"] + R[0]["text"] and R[0]["order"] == "1234500067", R)
ok("B3 the same words for every purchase", R[0]["title"] == "Star Trek Beam Me Up Bundle - GameStop - $99.99" and R[0]["text"].startswith("Bought by this PC. Seen by this PC at"), R)
two = A.build([], [dict(p[0]), dict(p[0], t=T0 + 40, order="999111222")], [], [], {})
ok("B4 two real orders stay two", len([x for x in two if x["group"] == "purchase"]) == 2)
ph = A.build([], [], [{"t": T0, "n": "The Hobbit Gift Bundle", "s": "Walmart", "p": 82.95, "cf": False, "o": "", "by": "SM-T738U"}], [], {})
ok("B5 a phone's purchase in the same style", ph[0]["title"] == "The Hobbit Gift Bundle - Walmart - $82.95" and ph[0]["text"] == "Bought by SM-T738U. Not confirmed by the store yet.", ph)
void = A.build([], [dict(p[0], check={"state": "removed"})], [], [], {}, void=("removed", "not_found"))
ok("B6 a crossed-out purchase says so", void[0]["kind"] == "VOID" and void[0]["text"].startswith("Not bought after all"))
ok("B7 a box is not its single pack", not A._same("The Hobbit Collector Booster", "The Hobbit Collector Booster Box") and A._same("Magic: The Gathering | The Hobbit Collector Booster Box (12 Packs)", H))
old = A.build([{"t": T0, "kind": "BOUGHT", "tid": "x", "title": "BOUGHT on Walmart - $82.95 - The Hobbit Gift Bundle", "text": ""}], [], [], [], {})
ok("B8 a purchase only the event record knows is not lost", len(old) == 1 and old[0]["group"] == "purchase" and "Gift Bundle - Walmart - $82.95" in old[0]["title"], old)
f = A.build([{"t": T0, "kind": "FAILED", "tid": "bb", "title": "not bought - Best Buy - Nauctis Secret Lair Bundle", "text": "FAILED - product page: the browser shows an error page instead of the store's page: ERR_HTTP2_PROTOCOL_ERROR"}, {"t": T0 - 8, "kind": "CHECKOUT", "tid": "bb", "title": "CHECKOUT STARTED -  - Nauctis Secret Lair Bundle", "text": ""}], [], [], [], {"bb": ("Nauctis Secret Lair Bundle", "Best Buy")})
ok("B9 a failed checkout: one line with the plain reason", len(f) == 1 and f[0]["text"].endswith("Not bought: the store's page did not load in time."), f)
need = A.build([{"t": T0, "kind": "CVV", "tid": "w", "title": "ACTION NEEDED - Walmart asks for your card's security code - X box", "text": ""}], [], [], [], {"w": ("X box", "Walmart")})
ok("B10 what needs you: a few words", need[0]["group"] == "problem" and need[0]["text"] == "The store asks for your card's security code.")
ok("B11 odd records break nothing", isinstance(A.build([{"kind": "RESULT"}, {}, {"t": None, "kind": "BOUGHT", "title": None}], [{}], [{}], [{"kind": "restock"}], {}), list))
many = A.build([], [], [], [{"t": T0 + i * 600, "kind": "restock", "source": "program", "tid": "w", "price": "10", "title": "Walmart - $10.00 - X box", "text": ""} for i in range(5)], {"w": ("X box", "Walmart")}, state=lambda t: "watch")
ok("B12 the same again within the hour is counted, not repeated", len(many) == 1 and "(5 times since" in many[0]["text"], many)
print(f"activity {N[0]} passed, {N[1]} failed")
# ---- C the report keeps what matters
import report
big = "SELF-CHECK ok\n" + "".join(f"--- part {i} ---\n" + "x" * 9000 + "\n" for i in range(20)) + "--- store sweepers (v64) ---\nSWEEP\n--- every checkout try of the last 14 days ---\nTRIES\n" + "".join(f"--- late {i} ---\n" + "y" * 9000 + "\n" for i in range(20)) + "--- log ---\nLAST LINE\n"
s_ = report.slim(big)
ok("C1 a long report keeps the readers' and the checkouts' parts, the head and the newest lines", len(s_) <= 240_000 and all(w in s_ for w in ("SELF-CHECK", "SWEEP", "TRIES", "LAST LINE")) and s_.index("SWEEP") < 2000)
ok("C2 a short report loses nothing", sorted(report.slim("a\n--- b ---\n1\n--- store sweepers ---\n2\n").split()) == sorted("a --- b --- 1 --- store sweepers --- 2".split()))
# ---- D Best Buy's numbers: a link without its number is read again
import matrix, tempfile, shutil
cat = json.load(open(next(f_ for f_ in (os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "mobile", "catalog.json"), "/home/claude/app/mobile/catalog.json") if os.path.exists(f_))))
matrix.BB_NUM.clear()
mine = [{"id": "g", "url": "https://www.bestbuy.com/product/magic-the-gathering-the-hobbit-gift-bundle/JJ8VP74PFT"}, {"id": "s", "url": "https://www.bestbuy.com/product/x/JJ8VP74ST6"}, {"id": "a", "url": "https://www.amazon.com/dp/B0GWSDDFFJ"}, {"id": "w", "url": "https://www.bestbuy.com/product/x/JJ0000000X"}]
ok("D1 without the list nothing is invented", matrix.bb_fill(mine) == 0 and "sku" not in mine[0])
n_ = matrix.take_central_bb(cat)
ok("D2 the central list brings the numbers", n_ >= 5 and matrix.BB_NUM.get("JJ8VP74PFT") == 6697164, (n_, len(matrix.BB_NUM)))
ok("D3 every link whose code is known gets its number, others are left alone", matrix.bb_fill(mine) >= 2 and mine[0]["sku"] == 6697164 and mine[1]["sku"] == 6697212 and "sku" not in mine[2] and "sku" not in mine[3], mine)
ok("D4 a number is learned from an address that carries both, and from a link's own number", matrix.bb_note("https://www.bestbuy.com/product/x/JJ1234567A/sku/6612345") and matrix.BB_NUM["JJ1234567A"] == 6612345 and matrix.bb_note("https://www.bestbuy.com/product/x/JJ1234567B", "6612346"))
ok("D5 rubbish in the list changes nothing", matrix.take_central_bb({"bb": {"JJ8VP74PFT": "abc", "": 5, "JJ1234567C": 12}}) == 0 and matrix.take_central_bb(None) == 0 and matrix.take_central_bb({"bb": []}) == 0 and matrix.BB_NUM["JJ8VP74PFT"] == 6697164)
ok("D6 the short address form is read too", matrix.sku_from_url("https://www.bestbuy.com/site/product/-/6697164") == 6697164 and matrix.sku_from_url("https://www.bestbuy.com/product/x/JJ8VP74PFT") is None)
allbb = [x["u"] for p_ in cat["products"] for x in (p_.get("sx") or []) if "bestbuy.com" in str(x.get("u") or "")]
no = [u for u in allbb if not (matrix.sku_from_url(u) or matrix.BB_NUM.get(matrix.bb_code(u) or ""))]
print("     Best Buy pages of the central list:", len(allbb), "without a number:", len(no), no[:6])
# ---- E who buys: no phone or tablet can switch this PC's buying off
import phonelink
T_ = time.time(); W_ = tempfile.mkdtemp()
S_ = lambda bm: {"on": True, "key": "k" * 44, "id": "x", "phones": {"tab": {"n": "SM-T738U", "at": T_, "seen": T_, "t": T_, "amz": True, "bm": bm, "v": "1.1.20"}}}
real_alive, real_linked = phonelink._alive, phonelink.linked
phonelink._alive = lambda s=None, now=None: (s or {}).get("phones") or {}; phonelink.linked = lambda s=None: True
ok("E1 'Instead of PC' on an older app: this PC buys", phonelink.buyer_mode(T_, S_("phone")) == "both" and phonelink.buyer_mode(T_, S_("both")) == "both" and phonelink.buyer_mode(T_, S_("pc")) == "pc")
ok("E2 it is known that this app does not wait for the PC (never two orders)", phonelink.old_only_buyer(T_, S_("phone")) and not phonelink.old_only_buyer(T_, S_("both")))
told = []; r_load, r_set = phonelink.load, phonelink.set_for
phonelink.load = lambda: S_("phone"); phonelink.set_for = lambda d, m, fo, now=None: told.append((d, m)) or True; phonelink._retired.clear()
a_ = [phonelink.retire_only_buyer(T_), phonelink.retire_only_buyer(T_ + 30), phonelink.retire_only_buyer(T_ + 700)]
ok("E3 it is set to 'buys' by itself, asked again every 10 minutes, not oftener", told == [("tab", "both")] * 2 and a_ == ["tab", None, "tab"], (told, a_))
phonelink.load = lambda: S_("both"); ok("E4 nothing is sent when there is nothing to change", phonelink.retire_only_buyer(T_ + 5000) is None and len(told) == 2)
phonelink.load, phonelink.set_for, phonelink._alive, phonelink.linked = r_load, r_set, real_alive, real_linked
import multibuy, relay
rc_, oo_ = relay.claim, phonelink.old_only_buyer
W1 = next(c for c in vars(multibuy).values() if isinstance(c, type) and hasattr(c, "_alive") and hasattr(c, "_health"))
src = open(os.path.join(PC, "multibuy.py"), encoding="utf-8").read()
ok("E5 no page of the program says 'Instead of PC' or 'first to order'", not re.search(r"instead of (this )?pc|first to order", re.sub(r"(?m)^\s*(#|//).*$|\"\"\"[\s\S]*?\"\"\"", "", open(os.path.join(PC, "app.py"), encoding="utf-8").read()), re.I))
# ---- F the browser that was renamed
import cpu_monitor as cm
ok("F1 'camoucat.exe' is known", "camoucat.exe" in cm.FF_NAMES and "Camoufox.EXE" in cm.FF_NAMES and "firefox" in cm.FF_NAMES and "chrome.exe" not in cm.FF_NAMES)
ok("F2 the next new name too; Chrome, Edge, Python, Windows' tools are not taken for it", not cm.FF_NAMES.plain("camoubird.exe") and all(cm.FF_NAMES.plain(x) for x in ("chrome.exe", "msedge.exe", "python3.13.exe", "pythonw.exe", "conhost.exe", "cmd.exe", "node.exe", "powershell.exe", "", None)))
ok("F3 every place that looks for it by name has the new one", all("camoucat" in open(os.path.join(PC, f), encoding="utf-8").read() for f in ("cpu_monitor.py", "app.py", "focus_guard.py", "boot_cleanup.py")))
# ---- G a closed buying browser is found within seconds, not at the next restock
class Ctx:
    dead = False
    def cookies(self, *a):
        if self.dead: raise RuntimeError("Target page, context or browser has been closed")
        return []
class Pg:
    err = None
    def is_closed(self): return False
    def evaluate(self, x):
        if self.err: raise RuntimeError(self.err)
        return 1
w = object.__new__(W1); w.ctx, w.page = Ctx(), Pg()
ok("G1 a browser that lives is left alone", w._alive() is True)
w._page_asked = 0; w.page.err = "Execution context was destroyed, most likely because of a navigation"
ok("G2 a page that is just moving on is not a closed browser", w._alive() is True)
w._page_asked = 0; w.page.err = "Page crashed"; ok("G3 a crashed page is", w._alive() is False)
w.page.err = None; w.ctx.dead = True; ok("G4 a closed browser is, at every look", w._alive() is False)
ok("G5 the look goes by the clock (10 s), also while jobs keep coming", multibuy.ALIVE_EVERY == 10.0 and src.index('getattr(self, "_looked", 0.0) >= ALIVE_EVERY') < src.index("job = self.q.get(timeout=min(60, ALIVE_EVERY))"))
# ---- H pictures by number
import thumbs
d_ = thumbs.direct_pictures([("bestbuy", "https://www.bestbuy.com/product/x/JJ8VP74PFT"), ("amazon", "https://www.amazon.com/dp/B0GWSDDFFJ?th=1"), ("walmart", "https://www.walmart.com/ip/1")])
ok("H1 Best Buy's photo by its number, Amazon's by its code", [x[0] for x in d_] == ["bestbuy", "amazon"] and "6697/6697164_sd.jpg" in d_[0][1] and "B0GWSDDFFJ" in d_[1][1], d_)
from PIL import Image; import io, random
def pic(w_, h_):
    im = Image.new("RGB", (w_, h_), (255, 255, 255)); px = im.load()
    for x_ in range(w_ // 6, w_ * 5 // 6):
        for y_ in range(h_ // 6, h_ * 5 // 6): px[x_, y_] = (random.randrange(255), 40, 90)
    b_ = io.BytesIO(); im.save(b_, "JPEG", quality=90); return b_.getvalue()
os.chdir(W_); asked = []; good = pic(500, 500)
def fake(u, mx=0, *a, **k):
    asked.append(u)
    if "bbystatic" in u: return good, "image/jpeg", u
    raise RuntimeError("HTTP 403")
rg = thumbs._get; thumbs._get = fake
try: got = thumbs.fetch_row_picture("nauctis the sunken realm|box", [("bestbuy", "https://www.bestbuy.com/product/x/JJ8VP74PFT")])
except Exception as e_: got = "error " + repr(e_)
ok("H2 a picture is made without opening the store's page", got and not str(got).startswith("error") and len(asked) == 1, (got, asked))
asked.clear(); good = pic(30, 30)
try: got = thumbs.fetch_row_picture("nauctis the sunken realm 2|box", [("bestbuy", "https://www.bestbuy.com/product/x/JJ8VP74PFT")])
except Exception as e_: got = "error " + repr(e_)
ok("H3 a store's tiny 'no photo' answer is not used, and the reason is written down", not got and "nauctis the sunken realm 2|box" in thumbs._state["why"], (got, thumbs._state["why"]))
thumbs._get = rg
ok("H4 draft night, gift and kit count as a bundle row", thumbs.title_fits("bundle", "Magic The Gathering Nauctis Draft Night") and thumbs.title_fits("bundle", "The Hobbit Gift Bundle") and not thumbs.title_fits("bundle", "Plush toy"))
# ---- I the sign-in window
import push_listener as pl
class Pr:
    pid = 0
    def poll(self): return None
m_ = pl.Manager.__new__(pl.Manager); import threading, collections
m_.lock = threading.RLock(); m_.requests = collections.deque(); m_.status = {"setup_open": True}; m_._setup_proc = Pr(); m_._setup_at = time.time(); m_.recording = False; m_._rec_at_open = False; m_.wanted = False; m_._br = None; m_._visible = True
ended = []; m_._end_setup = lambda quiet=False: (ended.append(1), setattr(m_, "_setup_proc", None))
m_.recording = True; m_.requests.append(("hide", {})); m_.requests.append(("enable", {}))
ok("I1 the start of the watching does not close the sign-in window", m_._setup_step() is True and not ended and m_.setup_wanted())
ok("I2 'hide' is dropped, other requests wait", [a for a, _ in m_.requests] == ["enable"], list(m_.requests))
fr_ = []; m_._setup_front = lambda again=0.0: fr_.append(again); m_.requests.append(("show", {})); ok("I2b 'Show window' puts it in front and leaves it open", m_._setup_step() is True and fr_ == [0.0] and not ended)
m_._setup_at = time.time() - pl.SETUP_MAX - 5; ok("I3 a forgotten window ends after half an hour", m_._setup_step() is False and ended == [1])
m_._setup_proc = Pr(); m_._setup_at = time.time(); m_.requests.append(("probe", {})); ok("I4 Done ends it at once, and the check follows", m_._setup_step() is False and len(ended) == 2 and any(a == "probe" for a, _ in m_.requests) and m_.wanted)
ok("I5 asked for but not open yet: the start does not take it away either", (m_.requests.append(("setup", {"urls": []})), m_.setup_wanted())[1])
# ---- J the own window, and Start again hours later
import keeper, lifeline
R_ = lambda t_: bool(re.fullmatch(keeper.OWN_TITLE, t_))
ok("J1 only Restalker's own window is closed: no tab, no other window, not the black one", R_("Restalker v175") and R_("Restalker v176b") and R_("Restalker (open in another window)") and not any(R_(x) for x in ("Restalker v175 - Google Chrome", "Restalker", "Restalker v175 - Profile 1 - Microsoft Edge", "Restalker v175 and 4 more pages", "MTG restock - Google Chrome")))
import app
calls = []; app._PAGE.update(last_poll=0.0, last_own=0.0, last_page=0.0); app.log = lambda *a, **k: None
ok("J2 no Chrome or Edge: an ordinary tab, at once", app._open_own("U", tab=lambda u: calls.append("tab"), own=lambda u: False) == "tab" and calls == ["tab"])
calls.clear(); app._open_own("U", tab=lambda u: calls.append("tab"), own=lambda u: True, wait=1.0); time.sleep(2.0); ok("J3 the window does not come: an ordinary tab after a while", calls == ["tab"], calls)
calls.clear(); app._open_own("U", tab=lambda u: calls.append("tab"), own=lambda u: True, wait=2.0); app._PAGE["last_page"] = time.time() + 1; time.sleep(3); ok("J4 it came: nothing more is opened", calls == [])
def upd(poll, own_):
    calls.clear(); app._PAGE.update(last_poll=0.0, last_own=0.0, last_page=0.0); app._open_page_once("U", True, opener=lambda u: calls.append("new"), wait=1.5, own=lambda u: calls.append("own"))
    if poll: app._PAGE["last_page"] = time.time() + .5
    if own_: app._PAGE["last_own"] = time.time() + .5
    time.sleep(2.6); return list(calls)
calls.clear(); app._PAGE.update(last_poll=0.0, last_own=0.0, last_page=0.0); app._open_page_once("U", True, opener=lambda u: calls.append("new"), wait=1.5, own=lambda u: calls.append("own")); app.app.test_client().get("/api/status"); time.sleep(.8); mid = list(calls); app.app.test_client().get("/api/status?own=1"); time.sleep(2)
ok("J6 the helper's own question is not taken for the page (found on Windows: a second window)", mid == [] and calls == [], (mid, calls))
kw, keeper.own_windows = keeper.own_windows, lambda close=False: ["Restalker v175"]
calls.clear(); app._PAGE.update(last_poll=0.0, last_own=0.0, last_page=0.0); app._open_page_once("U", False, opener=lambda u: calls.append("new"), wait=1.5, own=lambda u: calls.append("own")); app.app.test_client().get("/api/status?own=1"); time.sleep(2); j7 = list(calls)
calls.clear(); app._PAGE.update(last_poll=0.0, last_own=0.0, last_page=0.0); app._open_page_once("U", False, opener=lambda u: calls.append("new"), wait=1.0); time.sleep(2.2); keeper.own_windows = kw
ok("J7 started again while its window is still open: that window comes back, none is added; it does not come: a new one", j7 == [] and calls == ["new"], (j7, calls))
ok("J5 after an update: its own window comes back - nothing opens; an old tab comes back - it gets its own window; none - a new one", (upd(1, 1), upd(1, 0), upd(0, 0)) == ([], ["own"], ["new"]))
# ---- K after Close: the helper stays as long as a page still shows "Start again"
import urllib.request
from http.server import ThreadingHTTPServer
kd = tempfile.mkdtemp(); kk = keeper.Keeper(kd, 999999, 18001, "w0rd"); sv = ThreadingHTTPServer(("127.0.0.1", 0), keeper.handler(kk)); threading.Thread(target=sv.serve_forever, daemon=True).start()
def ks(path, post=False):
    try: return json.loads(urllib.request.build_opener(urllib.request.ProxyHandler({})).open(urllib.request.Request(f"http://127.0.0.1:{sv.server_address[1]}{path}", data=b"" if post else None, method="POST" if post else "GET"), timeout=5).read())
    except Exception as e_: return {"err": str(e_)}
kk.state, kk.quit_at = "closed", time.time() + 100
r_ = ks("/state?w=w0rd"); ok("K1 a page that asks keeps it there for a day", r_.get("state") == "closed" and kk.quit_at - time.time() > 80000, (r_, kk.quit_at - time.time()))
kk.quit_at = time.time() + 100; ks("/state?w=wrong"); ok("K2 not without the word", kk.quit_at - time.time() < 101)
kk.state, kk.quit_at = "up", time.time() + 20; ks("/state?w=w0rd"); ok("K3 a helper whose work is done still leaves", kk.quit_at - time.time() < 21)
seen_ = []; kk.job = lambda again, own=False: seen_.append((again, own)) or True
ks("/again?w=w0rd&own=1", True); ks("/again?w=w0rd", True); ks("/close?w=w0rd&own=1", True); ok("K4 it knows whether the page stands in its own window", seen_ == [(True, True), (True, False), (False, True)], seen_)
k2 = keeper.Keeper(kd, 999999, 18001, "w"); did = []; k2.close_program = lambda: (did.append("close"), time.sleep(1.0)); k2.open_program = lambda old_boot=None: did.append("open") or setattr(k2, "state", "up")
sf_ = keeper.start_file; keeper.start_file = lambda *a, **k: "same"; ra = k2.job(False); time.sleep(.3); rb = k2.job(True, True); rc = k2.job(False); time.sleep(4); keeper.start_file = sf_
ok("K6 Start again pressed while Close is still at work is done right after it - once", ra and rb and rc is False and did == ["close", "close", "open"] and k2.state == "up" and not k2.busy, (ra, rb, rc, did, k2.state))
import updater
ok("K5 the restart note it writes is the one the program looks for", os.path.join(updater.WORK, updater.FLAG) == keeper.FLAG)
import browser_fetch as bf
ran = []; bf.INSTALLS["camoufox"].update(state="not installed yet", tried=False); bf.start_engine_install("camoufox", None, runner=lambda c: ran.append(c) or (0, "")); time.sleep(.6)
ok("L1 after the add-on changed the browser library both of its browsers are put in place for it", ran and ran[-1][:3] == ["-m", "playwright", "install"] and set(ran[-1][3:]) == {"chromium", "firefox"}, ran)
lk = []; busy = [0, 0]
def slow(c):
    busy[0] += 1; busy[1] = max(busy); time.sleep(.15); busy[0] -= 1; lk.append(c); return 0, ""
for k_ in ("firefox", "stealth", "camoufox"): bf.INSTALLS[k_].update(state="not installed yet", tried=False); bf.start_engine_install(k_, None, runner=slow)
time.sleep(1.6); ok("L2 never two installs at the same moment (Windows does not let one replace what another is using)", len(lk) == 5 and busy[1] == 1, (len(lk), busy))
tries = []; bf.run_unbroken, rr = (lambda c, timeout=0: tries.append(c) or ((0 if len([x for x in tries if "pip" in x]) >= 2 else 1), "in use")), bf.run_unbroken
sl, bf.time.sleep = bf.time.sleep, lambda s: None
state = {"n": 0}
def th(n): state["n"] += 1; return state["n"] > 1
oi, bf.other_install = bf.other_install, lambda *a, **k: False
m1 = bf.mend_library(None, None, there=th); bf.time.sleep = sl; bf.run_unbroken = rr; bf.other_install = oi
ok("L3 a damaged library whose files are still in use is tried again, not left for the next start", m1 is True and len([c for c in tries if "pip" in c]) == 2 and bf.LIBRARY["state"] == "mended", (m1, tries, bf.LIBRARY))
import focus_guard as fg
from types import SimpleNamespace as SN
class U_:
    def __init__(s, at): s.at, s.n, s.put = at, 0, []
    def GetForegroundWindow(s): s.n += 1; return 7 if s.n >= s.at else 1
    def SetWindowPos(s, h, z, *a): s.put.append((h, z))
u1 = U_(4); fg._let_down(u1, SN(HWND=lambda z: z), 7, sleep=lambda s: None); u2 = U_(10 ** 9); fg._let_down(u2, SN(HWND=lambda z: z), 7, sleep=lambda s: time.sleep(.01), most=.2)
ok("M1 a window kept above the others is an ordinary one again once you work in it, or after a minute", u1.put == [(7, -2)] and u1.n == 4 and u2.put == [(7, -2)], (u1.put, u1.n, u2.put))
fg._why.clear(); fg.suspend(True, "tracker sign-in"); fg.suspend(False, "store sign-in"); m2a = fg._suspended; fg.suspend(False, "tracker sign-in"); m2b = fg._suspended
srcs = "".join(open(os.path.join(PC, f_), encoding="utf-8").read() for f_ in os.listdir(PC) if f_.endswith(".py") and f_ != "focus_guard.py")
bare = re.findall(r"focus_guard\.suspend\((?:[^(),]|\([^()]*\))*\)", srcs)
ok("M2 the start of the buying browser does not take the sign-in window out of your sight again: every pause has its own name", m2a is True and m2b is False and not bare, (m2a, m2b, bare))
print(f"all: {N[0]} passed, {N[1]} failed"); sys.stdout.flush(); os._exit(1 if N[1] else 0)
