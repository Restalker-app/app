"""v175: banners, trackers, browsers, activity, purchases, own window - the real pages in a real browser.
usage: python3 pc_v175_ui_test.py <program folder> [picture folder]"""
import sys, os, time, json, threading, tempfile, shutil, socket
P = os.path.abspath(sys.argv[1]); PIC = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else None
W = tempfile.mkdtemp(); sys.path.insert(0, P)
for f in os.listdir(P):
    if f.endswith((".yaml", ".json")) and f not in ("targets.yaml", "ui_state.yaml", "trackers.yaml"): shutil.copy(os.path.join(P, f), W)
os.chdir(W); os.environ["RK_TEST_NOEXIT"] = "1"
for k in ("https_proxy", "HTTPS_PROXY", "http_proxy", "HTTP_PROXY"): os.environ.pop(k, None)
import yaml
A = lambda i, u, n, c, **kw: dict({"id": i, "url": u, "match_name": n, "kind": "box", "max_price": c, "active": True, "tier": "core", "fetch_mode": "browser", "interval_sec": 5.0}, **kw)
yaml.safe_dump({"targets": [A("amazon_hobbit", "https://www.amazon.com/dp/B0GWSDDFFJ", "The Hobbit Collector Booster Box", 455.88), A("walmart_st", "https://www.walmart.com/ip/123456", "Star Trek Collector Booster Box", 400.0)]}, open("targets.yaml", "w"))
import logging; logging.getLogger("werkzeug").setLevel(logging.ERROR)
import app, matrix, amazon_buy, push_listener
import tracker_feed_poller as TP
app.TARGETS_PATH, app.TRACKERS_PATH = "targets.yaml", "trackers.yaml"
yaml.safe_dump({"trackers": [dict(id="gachaping", name="Gachaping", kind="event_page", feed_url="http://x", active=True, claimed_note="the product's public listing"), dict(id="your_discord", name="Your Discord server", kind="discord_in", active=False)], "excluded": []}, open("trackers.yaml", "w"))
matrix.load_ui(); app.log = lambda m, *a, **k: None; app.search_other_stores = lambda *a, **k: ""; app.STATE["running"] = True
out = []
def say(n, ok, more=""):
    out.append(bool(ok)); print(("PASS " if ok else "FAIL ") + n + (("  | " + str(more)[:400]) if more else ""), flush=True)
now = time.time()
class M:                                       # the alert browser's state, as the page is told it
    st = {"connected": True, "trackers": {"trackalacker": {"checked_at": now, "permission": "granted", "tab_open": True, "alerts_seen": 0}, "hotstock": {"checked_at": now, "permission": "default", "alerts_seen": 0}}, "recent": [], "events": 0, "setup_open": False}
    asked = []
    def snapshot(self): return json.loads(json.dumps(self.st))
    def request(self, a, **k): self.asked.append(a)
    def __getattr__(self, n): return lambda *a, **k: None
real = push_listener.manager; push_listener.manager = lambda *a, **k: M()
app.STATUS["trackers"]["trackalacker_page"] = {"ok": True, "checked_at": now + 600}
from werkzeug.serving import make_server
s = socket.socket(); s.bind(("127.0.0.1", 0)); PORT = s.getsockname()[1]; s.close()
srv = make_server("127.0.0.1", PORT, app.app, threaded=True); threading.Thread(target=srv.serve_forever, daemon=True).start()
U = f"http://127.0.0.1:{PORT}"
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    b = pw.chromium.launch(); cx = b.new_context(viewport={"width": 1400, "height": 850}); pg = cx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    shot = lambda n: pg.screenshot(path=os.path.join(PIC, n)) if PIC else None
    pg.goto(U + "/", wait_until="domcontentloaded"); pg.wait_for_timeout(5000)
    say("0 the title carries the version", "v175" in pg.title(), pg.title())
    say("1 no banner while nothing is wrong (his picture: 'TrackaLacker: read straight from its public page')", not pg.is_visible("#pushBanner") and "read straight" not in pg.inner_text("body"), pg.inner_text("#pushBanner"))
    vis = pg.evaluate("[...document.querySelectorAll('.dash > div')].filter(e => e.offsetHeight && getComputedStyle(e).borderTopWidth === '2px' && getComputedStyle(e).borderTopStyle === 'solid').map(e => e.id + ': ' + e.innerText.slice(0, 80))")
    say("2 no other boxed notice either", not vis, vis); shot("products.png")
    M.st["setup_open"] = True; pg.wait_for_timeout(2500)
    say("3 the sign-in window is open: one line with Done", pg.is_visible("#pushBanner") and "Done" in pg.inner_text("#pushBanner") and len(pg.inner_text("#pushBanner")) < 110, pg.inner_text("#pushBanner"))
    pg.click("#pushBanner button >> nth=1"); pg.wait_for_timeout(400); pg.click("#pushBanner button >> nth=0"); pg.wait_for_timeout(500); say("4 Show window and Done ask for just that", M.asked[-2:] == ["show", "probe"], M.asked)
    M.st["setup_note"] = "This tracker is checking your browser."; pg.wait_for_timeout(2500); say("5 a site that checks the browser is said there", "checking your browser" in pg.inner_text("#pushBanner"))
    M.st["setup_open"] = False; M.st["setup_note"] = ""; pg.wait_for_timeout(2500); say("6 gone when the window is", not pg.is_visible("#pushBanner"))
    pg.goto(U + "/trackers", wait_until="domcontentloaded"); pg.wait_for_timeout(3000); tx = pg.inner_text("#pagebody"); shot("trackers.png")
    say("7 Trackers: no Discord server set-up, no bot, no webhook", not any(w in tx.lower() for w in ("webhook", "bot", "set up discord", "developer")), tx[:600])
    say("8 Trackers: a tracker read from its public page says so in green words, a sign-in is optional", "Reading its public page" in tx and "optional" in tx, tx[:500])
    pg.click("text=Discord alerts from other trackers"); pg.wait_for_timeout(300); say("9 how other trackers' Discord alerts get in: two steps, on the phone", "Trackers on this phone" in pg.inner_text("#discordBox") and pg.locator("#discordBox li").count() == 2); shot("trackers_discord.png")
    say("10 the whole page is short", len(tx) < 1100, len(tx))
    pg.goto(U + "/browsers", wait_until="domcontentloaded"); pg.wait_for_timeout(3500); tx = pg.inner_text("#pagebody"); shot("browsers.png")
    row = [x for x in tx.split("\n") if "racker alerts" in x]
    say("11 Browsers: tracker alerts 'listening', no greyed switch", "listening" in tx and pg.evaluate("[...document.querySelectorAll('#pagebody tr')].filter(r => /Tracker alerts/.test(r.innerText)).every(r => !r.querySelector('input'))"), row)
    M.st["connected"] = False; pg.reload(); pg.wait_for_timeout(3500); say("12 ... 'connecting again by itself' when it is not", "connecting again" in pg.inner_text("#pagebody")); M.st["connected"] = True
    # the activity and the purchases
    pg.goto(U + "/activity", wait_until="domcontentloaded"); pg.wait_for_timeout(1500); shot("activity.png")
    say("13 Activity opens", "Restocks and purchases" in pg.inner_text("#pagebody"))
    ol = pg.evaluate("[orderLink('GameStop','1234500067',true), orderLink('Amazon','111-2223334-5556667',true), orderLink('Walmart','',true), orderLink('Costco','123456',true)]")
    say("13b every purchase shows its order number once, as the link", ol[0].count("1234500067") == 1 and "gamestop.com" in ol[0] and ">Order 111-2223334-5556667<" in ol[1] and "your Walmart orders" in ol[2] and ol[3] == "Order 123456", ol)
    ph = pg.evaluate("""purchHtml([{t: Date.now()/1000, store: 'GameStop', product: 'Star Trek Bundle', price: 99.99, order: '1234500067', by: 'Edge', key: 'k'}])""")
    say("13c ... in the Purchases box too", ph.count("1234500067") == 1 and "undefined" not in ph, ph[-500:])
    # own window: Restalker's page as an app window makes an older tab step aside; both know what they are
    say("14 a tab is a tab", app._PAGE["last_page"] > 0 and app._PAGE["last_own"] == 0)
    p2 = cx.new_page(); p2.add_init_script("const _m = window.matchMedia.bind(window); window.matchMedia = q => /standalone/.test(q) ? {matches: true, addListener(){}, addEventListener(){}} : _m(q);")
    pg.goto(U + "/", wait_until="domcontentloaded"); pg.wait_for_timeout(2000); p2.goto(U + "/", wait_until="domcontentloaded"); p2.wait_for_timeout(3000)
    say("15 the own window tells the program", app._PAGE["last_own"] > now); say("16 the old tab steps aside by itself", "open in another window" in pg.inner_text("body") and "Restalker is open" not in p2.inner_text("body")[:200], pg.inner_text("body")[:120])
    c0 = app._PAGE["closed_at"]; pg.close(); time.sleep(1); say("17 closing the tab that stepped aside does not close the program", app._PAGE["closed_at"] == c0)
    p2.close(); time.sleep(1); say("18 closing the own window does", app._PAGE["closed_at"] > c0)
    say("19 no script errors", not errs, errs[:3]); b.close()
print(f"{sum(out)} of {len(out)} passed"); os._exit(0 if all(out) else 1)
