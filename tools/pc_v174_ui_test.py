"""v174: the product table and the product window in a real browser, with the real page and a sample list.
usage: python3 pc_v174_ui_test.py <program folder> [picture folder]"""
import sys, os, time, json, threading, tempfile, shutil, socket
P = os.path.abspath(sys.argv[1]); PIC = sys.argv[2] if len(sys.argv) > 2 else None
W = tempfile.mkdtemp(); sys.path.insert(0, P)
for f in os.listdir(P):
    if f.endswith((".yaml", ".json")) and f not in ("targets.yaml", "ui_state.yaml"): shutil.copy(os.path.join(P, f), W)
os.chdir(W); os.environ["RK_TEST_NOEXIT"] = "1"
for k in ("https_proxy", "HTTPS_PROXY", "http_proxy", "HTTP_PROXY"): os.environ.pop(k, None)
import yaml
A = lambda i, a, n, k, c, **kw: dict({"id": i, "url": "https://www.amazon.com/dp/" + a, "match_name": n, "kind": k, "max_price": c, "active": True, "tier": "core", "fetch_mode": "browser", "interval_sec": 5.0}, **kw)
T = [A("amazon_hobbit", "B0GWSDDFFJ", "The Hobbit Collector Booster Box", "box", 455.88), A("amazon_hobbit_2", "B0GWSDDFF2", "The Hobbit Collector Booster Box", "box", 455.88, extra_link=True),
     dict(A("bestbuy_hobbit", "X", "The Hobbit Collector Booster Box", "box", 455.88), url="https://www.bestbuy.com/product/x/JJ8VP7KQJ9", sku=6678107),
     dict(A("gamestop_hobbit", "X", "The Hobbit Collector Booster Box", "box", 455.88), url="https://www.gamestop.com/x/20036547.html"),
     A("amazon_eld", "B07VQ2NF7D", "Throne of Eldraine Collector Booster Box", "box", 400.0), A("amazon_nauctis", "B0AAAAAAA3", "Nauctis The Sunken Realm Secret Lair Bundle", "bundle", 95.0)]
yaml.safe_dump({"targets": T}, open("targets.yaml", "w")); yaml.safe_dump({"trackers": [], "excluded": []}, open("trackers.yaml", "w"))
now = time.time(); iso = lambda t: time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime(t))
with open("ground_truth.csv", "w") as f:
    f.write("timestamp_utc,target_id,event,url,window_start_utc,window_sec,price\n")
    for h in (0.2, 0.4, 30): f.write(f"{iso(now - h * 3600)},gamestop_hobbit,RESTOCK,u,,,455.88\n")
cen = {"h": {"B0GWSDDFFJ": [[20700 + i * 3, 500 + i, i % 4] for i in range(30)]}, "y": {}}
json.dump(cen, open("tcg_history.json", "w"))
out = []
def say(n, ok, more=""):
    out.append(bool(ok)); print(("PASS " if ok else "FAIL ") + n + (("  | " + str(more)[:300]) if more else ""), flush=True)
import app, matrix
app.TARGETS_PATH, app.TRACKERS_PATH = "targets.yaml", "trackers.yaml"
matrix.load_ui(); app.log = lambda m, *a, **k: None
app.search_other_stores = lambda *a, **k: ""
app.STATE["running"] = True
t = app.STATUS["targets"]
t["gamestop_hobbit"] = {"status": "IN_STOCK", "price": 455.88, "checked_at": now - 20, "show": {"status": "IN_STOCK", "price": 455.88}, "last_good": {"status": "IN_STOCK", "price": 455.88, "at": now - 20}}
t["amazon_hobbit"] = {"status": "OUT_OF_STOCK", "price": 679.43, "high_price": True, "checked_at": now - 50, "show": {"status": "OUT_OF_STOCK", "price": 679.43, "high": True}, "last_good": {"status": "OUT_OF_STOCK", "price": 679.43, "high": True, "at": now - 50}}
t["amazon_eld"] = {"status": "OUT_OF_STOCK", "price": None, "checked_at": now - 80, "last_good": {"status": "OUT_OF_STOCK", "price": None, "at": now - 80}}
s = socket.socket(); s.bind(("127.0.0.1", 0)); PORT = s.getsockname()[1]; s.close()
from werkzeug.serving import make_server
srv = make_server("127.0.0.1", PORT, app.app, threaded=True); threading.Thread(target=srv.serve_forever, daemon=True).start()
from playwright.sync_api import sync_playwright
K = "the hobbit|box"
with sync_playwright() as pw:
    b = pw.chromium.launch(); pg = b.new_page(viewport={"width": 1500, "height": 950}); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.goto(f"http://127.0.0.1:{PORT}/", wait_until="domcontentloaded"); pg.wait_for_selector("#mx .mxheart", timeout=20000); pg.wait_for_timeout(1800)
    shot = lambda n, **k: pg.screenshot(path=os.path.join(PIC, n), **k) if PIC else None
    say("0 the page's title carries the version", "Restalker v" in pg.title(), pg.title())
    rows = lambda: pg.eval_on_selector_all("#mx .mode[data-key]", "e => e.map(x => x.dataset.key)")
    say("1 every product is there", set(rows()) == {K, "throne of eldraine|box", "nauctis the sunken realm|bundle"}, rows())
    shot("table.png")
    # favorites
    pg.click(f'#mx .mxheart[data-key="{K}"]'); pg.wait_for_timeout(500)
    say("2 the heart fills, is kept, and says so", matrix.is_fav(K) and "on" in pg.get_attribute(f'#mx .mxheart[data-key="{K}"]', "class") and "Added to favorites" in pg.inner_text("#mxmsg"))
    pg.click('#mxChips button[data-v="fav"]'); pg.wait_for_timeout(200); say("3 the Favorites view shows only them", rows() == [K], rows())
    pg.click('#mxChips button[data-v="in"]'); pg.wait_for_timeout(200); say("4 In stock shows what is in stock now", rows() == [K], rows())
    pg.click('#mxChips button[data-v="all"]'); pg.wait_for_timeout(200)
    # move to set
    nk = "nauctis the sunken realm|bundle"
    pg.click(f'#mx a[data-act="moveto"][data-key="{nk}"]'); pg.wait_for_selector("#mxMoveTo"); opts = pg.eval_on_selector_all("#mxSetList option", "e => e.map(x => x.value)")
    say("5 Move to set offers your sets", "The Hobbit" in opts and "Throne of Eldraine" in opts, opts)
    pg.fill("#mxMoveTo", "The Hobbit"); pg.click("#mxMoveOk"); pg.wait_for_timeout(900)
    r = {p["key"]: p for p in matrix.build(app._targets_snapshot())["products"]}
    say("6 it stands in that set, its name says the rest, nothing else changed", r[nk]["title"] == "The Hobbit" and r[nk]["label"].startswith("Nauctis") and r[nk]["name"].startswith("Nauctis the Sunken Realm") and len(rows()) == 3, r[nk]["label"])
    heads = pg.eval_on_selector_all("#mx tr.mxset .gname", "e => e.map(x => x.innerText.trim())"); say("7 one heading per set (no set twice)", len(heads) == len(set(heads)) == 2, heads)
    # rename never merges
    ok, msg = app.rename_product(nk, "The Hobbit Bundle"); ok2, msg2 = app.rename_product("the hobbit|bundle", "Nauctis The Sunken Realm Secret Lair Bundle")
    say("8 rename to a free name works, back too, and the set you chose stays with it", ok and ok2 and matrix.moved_to(nk) == "The Hobbit", (msg, msg2))
    T2 = app._targets_snapshot(); ok3, msg3 = app.rename_product("throne of eldraine|box", "The Hobbit Collector Booster Box")
    say("9 rename onto another product's name is refused - nothing merges", not ok3 and "already" in msg3 and app._targets_snapshot() == T2, msg3)
    # own line
    pg.click('#mx a[data-act="ownline"]'); pg.wait_for_timeout(900)
    say("10 the second Amazon page has a line of its own", "the hobbit~2|box" in rows() and len(rows()) == 4 and all(matrix.key_of(x) == "the hobbit~2|box" for x in app._targets_snapshot() if x["id"] == "amazon_hobbit_2"), rows())
    say("10b ... and is still checked by the same words, under the same MSRP", app._describe_target("amazon_hobbit_2")["product"] == app._describe_target("amazon_hobbit")["product"] and app._describe_target("amazon_hobbit_2")["msrp"] == 455.88)
    # product window
    pg.click(f'#mx .pic[data-key="{K}"]'); pg.wait_for_selector("#mxHistBox .card", timeout=8000); pg.wait_for_timeout(700); txt = pg.inner_text("#mxHistBox")
    say("11 a click on the PICTURE opens the product window: price, cap, TCG history, stores, restocks", all(w in txt for w in ("Lowest now", "$455.88", "Your cap", "TCG market price", "Latest restocks", "Stores", "Best Buy", "GameStop", "How many", "Mute this product")), txt[:160])
    say("12 today's count per store", "GameStop 2×" in txt or "GameStop 2x" in txt.lower(), [l for l in txt.split("\n") if "Today" in l])
    bars = pg.eval_on_selector_all('#mxHistBox svg[aria-label="price bar"] text', "e => e.map(x => { const r = x.getBoundingClientRect(); return [x.textContent, r.left, r.right, r.top, r.bottom]; })")
    lap = [(a[0], c[0]) for i, a in enumerate(bars) for c in bars[i + 1:] if a[1] < c[2] and c[1] < a[2] and a[3] < c[4] - 1 and c[3] < a[4] - 1]
    say("13 no two labels of the price bar overlap", not lap and len(bars) >= 5, (lap, [x[0] for x in bars]))
    shot("window.png"); 
    if PIC: pg.locator("#mxHistBox").evaluate("e => { e.style.maxHeight = 'none'; }"); pg.locator("#mxHistBox").screenshot(path=os.path.join(PIC, "window_full.png")); pg.locator("#mxHistBox").evaluate("e => { e.style.maxHeight = ''; }")
    pg.fill("#mxWCap", "470"); pg.press("#mxWCap", "Tab"); pg.wait_for_timeout(900)
    say("14 a cap typed in the window is saved for every store of the product", {x["max_price"] for x in app._targets_snapshot() if matrix.key_of(x) == K} == {470.0})
    pg.click("#mxHistBox .mxheart"); pg.wait_for_timeout(400); say("15 the heart in the window works too", not matrix.is_fav(K))
    pg.keyboard.press("Escape"); pg.wait_for_timeout(200); pg.click(f'#mx .mxhist[data-key="{K}"]'); pg.wait_for_selector("#mxHistBox .card"); say("16 a click on the NAME opens it too", True); pg.keyboard.press("Escape")
    # snooze, hours
    pg.click("#mxSnooze"); pg.wait_for_timeout(700); say("17 Snooze 3 h", 2.9 * 3600 < matrix.snoozed_until() - time.time() <= 3 * 3600 + 1 and "Snoozed until" in pg.inner_text("#mxSnooze"), pg.inner_text("#mxSnooze"))
    pg.click("#mxSnooze"); pg.wait_for_timeout(700); say("18 ... and on again", matrix.snoozed_until() == 0 and pg.inner_text("#mxSnooze") == "Snooze 3 h")
    pg.check("#mxHrOn"); pg.wait_for_timeout(800); pg.select_option("#mxHrA", "540"); pg.wait_for_timeout(800); say("19 watch hours are set from the page", matrix.hours() == {"on": True, "from": 540, "to": 1380}, matrix.hours())
    pg.uncheck("#mxHrOn"); pg.wait_for_timeout(600); say("20 ... and off", not matrix.hours()["on"])
    # add with a set and an own category; category rename / remove
    pg.fill("#mxNewName", "Final Fantasy Gift Tin"); pg.fill("#mxNewKind", "Gift Tin"); pg.fill("#mxNewSet", "The Hobbit"); pg.fill("#mxNewCap", "50"); pg.click('button[data-act="addprod"]'); pg.wait_for_timeout(1200)
    nw = [p for p in matrix.build(app._targets_snapshot())["products"] if p["kind"] == "gift_tin"]
    say("21 a new product goes straight into the set you chose", nw and nw[0]["title"] == "The Hobbit", nw and (nw[0]["title"], nw[0]["label"]))
    say("22 a category in use cannot be removed, but renamed", not matrix.kind_edit([], "gift_tin")[0] and matrix.kind_edit([], "gift_tin", "Tin")[0] and not matrix.kind_edit([], "box", "x")[0])
    app._mx_apply("rmproduct", {"key": nw[0]["key"]}); say("23 ... removed once nothing uses it", matrix.kind_edit(app._targets_snapshot(), "gift_tin")[0] and not any(k == "gift_tin" for k, _ in matrix.kind_options()))
    # clickable = link colour
    bad = pg.evaluate("""() => [...document.querySelectorAll('#mx a')].filter(a => a.offsetParent && (getComputedStyle(a).cursor !== 'pointer' || !['rgb(9, 105, 218)', 'rgb(180, 35, 24)', 'rgb(255, 255, 255)'].includes(getComputedStyle(a).color))).map(a => a.innerText + ' ' + getComputedStyle(a).color).slice(0, 8)""")
    say("24 everything clickable in the table has the link colour and a hand", not bad, bad)
    say("25 'Refresh links' instead of 'find at the other stores'", "find at the other stores" not in pg.content().split("<script")[0] and pg.locator('#mx a:has-text("Refresh links")').count() > 0)
    pg.set_viewport_size({"width": 1500, "height": 700}); pg.wait_for_timeout(300); v0 = pg.is_visible("#mxTop"); pg.mouse.move(700, 600); pg.mouse.wheel(0, 900); pg.wait_for_timeout(700); v1 = pg.is_visible("#mxTop")      # (the mouse wheel, as you do it)
    pos = "Math.max(window.scrollY, (document.getElementById('pagebody') || {scrollTop: 0}).scrollTop)"
    if v1: pg.click("#mxTop"); pg.wait_for_function(pos + " < 2", timeout=6000)
    say("26 the back-to-top button appears after scrolling and works", not v0 and v1 and pg.evaluate(pos) < 2, (v0, v1, pg.evaluate(pos)))
    say("27 no error on the page", not errs, errs[:3])
    b.close()
print("ALL PASS" if all(out) else "SOME FAILED", f"{sum(out)}/{len(out)}"); os._exit(0 if all(out) else 1)
