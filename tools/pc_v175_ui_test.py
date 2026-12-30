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
    kw = []
    def request(self, a, **k): self.asked.append(a); self.kw.append(k)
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
    say("0 the title carries the version", app.KIT_VERSION in pg.title(), pg.title())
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
    say("10 the whole page is short", len(tx) < 1400, len(tx))      # (v177: one tracker more - Restock Buddy)
    names = pg.evaluate("[...document.querySelectorAll('.rkt tr td:nth-child(2) .trk-open, .rkt tr td:nth-child(2) .nm')].map(e => e.innerText)")
    say("10b every tracker has its row, on or off (Restockd and Discord too)", all(any(w in n for n in names) for w in ("TrackaLacker (your", "HotStock (your", "Discord (your servers)", "Restockd", "NowInStock")), names)
    pg.click("a.trk-open:has-text('HotStock (your account)')"); pg.wait_for_timeout(600)
    say("10c a tracker's name opens it, in the browser that holds its sign-in", M.asked[-1] == "setup" and M.kw[-1] == {"urls": ["https://www.hotstock.io/settings"], "open": "HotStock"}, (M.asked[-1], M.kw[-1])); shot("trackers_open.png")
    say("10d ... and so does its status ('signed in'), also for TrackaLacker", "Signed in, listening" in pg.evaluate("(() => { const k = pushGood; window.pushGood = () => true; const h = describePush({connected: true}, {}, null).html; window.pushGood = k; return h; })()") and pg.locator("#pushstatus-trackalacker a.trk-open").count() == 1); pg.click("#pushstatus-trackalacker a.trk-open"); pg.wait_for_timeout(600)
    say("10e ... TrackaLacker opens on its own list of alerts", M.kw[-1].get("urls") == ["https://www.trackalacker.com/products/followed"], M.kw[-1])
    pg.click("a.trk-open:has-text('Discord (your servers)')"); pg.wait_for_timeout(600); say("10f ... also while its switch is off", M.kw[-1].get("open") == "Discord", M.kw[-1])
    say("10g a public page opens in a tab of its own", pg.get_attribute("a.trk-open:has-text('NowInStock')", "href").startswith("https://www.nowinstock.net") and pg.get_attribute("a.trk-open:has-text('NowInStock')", "target") == "_blank")
    M.st["setup_open"] = True; M.st["setup_for"] = "HotStock"; pg.wait_for_timeout(2500); say("10h the line above says which one is open", "HotStock is open in its own window" in pg.inner_text("#pushBanner") and "Done" in pg.inner_text("#pushBanner"), pg.inner_text("#pushBanner")); M.st["setup_open"] = False; M.st["setup_for"] = "" 
    # who buys: one switch per device and three quick choices, this PC's too
    import phonelink
    en = {"v": True}; amazon_buy.enabled = lambda: en["v"]; amazon_buy.set_enabled = lambda v, *a, **k: en.update(v=bool(v))
    phonelink.new_link(); ls = phonelink.load(); ls["pubAt"] = now
    for d, nm in (("p-1", "Galaxy phone"), ("p-2", "Tablet")): ls.setdefault("phones", {})[d] = {"at": time.time(), "nm": nm, "bm": "both", "amz": True, "av": 58, "vn": "1.1.21", "fo": True}
    phonelink.save(ls); pg.goto(U + "/", wait_until="domcontentloaded"); pg.wait_for_timeout(2500); pg.click("#linkBtn"); pg.wait_for_timeout(1500); tx2 = pg.inner_text("#linkBox"); shot("who.png")
    say("10i Phone: who buys, three quick choices, a switch for this PC and every device", all(w in tx2 for w in ("All devices", "Phones only", "PC only", "Galaxy phone", "Tablet")) and "ordered once" not in tx2, tx2[:900])
    pg.click("#linkBox >> text=Phones only"); pg.wait_for_timeout(1500); w = phonelink.load()["wb"]
    say("10j 'Phones only': this PC's buying goes off, the phones stay on", not en["v"] and all(w[d][0] == 1 for d in ("p-1", "p-2") if d in w), (en, w)); pg.click("#linkBox >> text=All devices"); pg.wait_for_timeout(1200); say("10k 'All devices': on again", en["v"])
    phonelink.unlink()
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
    say("15 the own window tells the program", app._PAGE["last_own"] > now); say("16 the old tab steps aside by itself", "open in its own window" in pg.inner_text("body") and "Show the window" in pg.inner_text("body") and "Restalker is open" not in p2.inner_text("body")[:200], pg.inner_text("body")[:120])
    # v176: a tab that comes later leaves the lead too; the tab you choose gets it, and the program knows (no second window after an update)
    p3 = cx.new_page(); p3.goto(U + "/", wait_until="domcontentloaded"); p3.wait_for_timeout(2500); say("16b a tab opened while the own window stands leaves it the lead", "open in its own window" in p3.inner_text("body") and "Restalker is open" not in p2.inner_text("body")[:200], p3.inner_text("body")[:120])
    # the own window closed with its X while a tab stands behind it: the tab says so and offers both ways, it never comes to life by itself
    p4 = cx.new_page(); p4.goto(U + "/", wait_until="domcontentloaded"); p4.wait_for_timeout(2000); q0 = app._PAGE["last_page"]
    p4.evaluate("window.__was = BroadcastChannel; document.dispatchEvent(new Event('visibilitychange'))"); p4.wait_for_timeout(2200); say("16g looked at while the own window stands: unchanged", "open in its own window" in p4.inner_text("body"), p4.inner_text("body")[:90])
    p2.close(); time.sleep(.5); c9 = app._PAGE["closed_at"]; p4.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); p4.wait_for_timeout(3500)
    say("16h looked at after its X: it says the window is closed, and the program may close", "window is closed" in p4.inner_text("body") and "Open the window" in p4.inner_text("body") and "Use this tab" in p4.inner_text("body") and app._PAGE["last_poll"] < c9 + 1.0, (p4.inner_text("body")[:90], app._PAGE["last_poll"] - c9))
    import taskbar; how = []; taskbar.show_page = lambda u, opener=None: how.append(u) or "opened"; p4.evaluate("showOwn()"); p4.wait_for_timeout(800); say("16i 'Open the window' asks the program for it", how == [U.replace("127.0.0.1", "127.0.0.1")] or how, how); p4.close()
    p2 = cx.new_page(); p2.add_init_script("const _m = window.matchMedia.bind(window); window.matchMedia = q => /standalone/.test(q) ? {matches: true, addListener(){}, addEventListener(){}} : _m(q);"); p2.goto(U + "/", wait_until="domcontentloaded"); p2.wait_for_timeout(2500); app._PAGE["closed_at"] = 0.0
    p3.evaluate("useThisTab()"); p3.wait_for_timeout(4000); w = "" if p2.is_closed() else p2.inner_text("body")[:80]
    say("16c 'Use this tab instead': the tab is live, the own window steps aside", "Restalker is open" not in p3.inner_text("body")[:200] and (p2.is_closed() or "Restalker is open" in w), (p3.inner_text("body")[:80], w))
    t9 = time.time(); p3.wait_for_timeout(2500); say("16d and the program takes the chosen tab for the page (no new window at the next update)", app._PAGE["last_own"] > t9)
    c0 = app._PAGE["closed_at"]
    if not p2.is_closed(): p2.close()
    time.sleep(1); say("16e the window that stepped aside closes without closing the program", app._PAGE["closed_at"] == c0)
    p2 = cx.new_page(); p2.add_init_script("const _m = window.matchMedia.bind(window); window.matchMedia = q => /standalone/.test(q) ? {matches: true, addListener(){}, addEventListener(){}} : _m(q);")
    p3.close(); time.sleep(.5); p2.goto(U + "/", wait_until="domcontentloaded"); p2.wait_for_timeout(2500); say("16f the own window opened again is live", "Restalker is open" not in p2.inner_text("body")[:200])
    c0 = app._PAGE["closed_at"]; pg.close(); time.sleep(1); say("17 closing the tab that stepped aside does not close the program", app._PAGE["closed_at"] == c0)
    p2.close(); time.sleep(1); say("18 closing the own window does", app._PAGE["closed_at"] > c0)
    say("19 no script errors", not errs, errs[:3]); b.close()
print(f"{sum(out)} of {len(out)} passed"); os._exit(0 if all(out) else 1)
