"""v174: the program's own parts, without a browser. usage: python3 pc_v174_test.py <program folder>"""
import sys, os, time, json, tempfile, shutil, threading, types
P = os.path.abspath(sys.argv[1]); W = tempfile.mkdtemp()
for f in os.listdir(P):
    if f.endswith((".yaml", ".json")) and f not in ("targets.yaml", "ui_state.yaml"): shutil.copy(os.path.join(P, f), W)
sys.path.insert(0, P); os.chdir(W); os.environ["RK_TEST_NOEXIT"] = "1"
out = []
def ok(n, v, more=""):
    out.append(bool(v)); print(("PASS " if v else "FAIL ") + n + (("  | " + str(more)[:300]) if more else ""), flush=True)
import yaml
A = lambda i, a, n, k="box", c=400.0, **kw: dict({"id": i, "url": "https://www.amazon.com/dp/" + a, "match_name": n, "kind": k, "max_price": c, "active": True}, **kw)
T = [A("amazon_hobbit", "B0GWSDDFFJ", "The Hobbit Collector Booster Box"), dict(A("bestbuy_hobbit", "", "The Hobbit Collector Booster Box"), url="https://www.bestbuy.com/product/x/JJ8VP7KQJ9"),
     A("amazon_eld", "B07VQ2NF7D", "Throne of Eldraine Collector Booster Box")]
yaml.safe_dump({"targets": T}, open("targets.yaml", "w")); yaml.safe_dump({"trackers": [], "excluded": []}, open("trackers.yaml", "w"))
import app, matrix, phonelink, report, push_listener, sweep, multibuy, hotness, predict, amazon_buy, relay, notify, keeper
app.TARGETS_PATH, app.TRACKERS_PATH = "targets.yaml", "trackers.yaml"; matrix.load_ui(); logs = []; app.log = lambda m, *a, **k: logs.append(str(m))
tg = lambda i: next(t for t in app._targets_snapshot() if t["id"] == i)
now = time.time()
# ---- store pages: approved for everyone / set on a linked device
U = "https://www.bestbuy.com/product/x/JJ8VP7KQJ9/sku/6678107"
n = app._pages_apply([["B0GWSDDFFJ", "bestbuy", U, (now - 100) * 1000]], "test")
ok("P1 an approved page is taken, with its Best Buy number", n == 1 and tg("bestbuy_hobbit")["url"] == U and tg("bestbuy_hobbit")["sku"] == 6678107, tg("bestbuy_hobbit"))
ok("P2 the same approval again changes nothing", app._pages_apply([["B0GWSDDFFJ", "bestbuy", U, (now - 100) * 1000]], "test") == 0)
app._mx_apply("link", {"key": "the hobbit|box", "store": "bestbuy", "url": "https://www.bestbuy.com/product/mine/JJ8VP7KQJ9/sku/6678107", "id": "bestbuy_hobbit"})
ok("P3 a page you set yourself later stays", app._pages_apply([["B0GWSDDFFJ", "bestbuy", "https://www.bestbuy.com/site/other/6678107.p?skuId=6678107", (now - 50) * 1000]], "test") == 0 and "/mine/" in tg("bestbuy_hobbit")["url"])
ok("P4 ... a newer approval is taken again", app._pages_apply([["B0GWSDDFFJ", "bestbuy", "https://www.bestbuy.com/site/other/6678107.p?skuId=6678107", (time.time() + 5) * 1000]], "test") == 1 and "/other/" in tg("bestbuy_hobbit")["url"])
ok("P5 a page of another store, an odd address or an unknown product is never taken", app._pages_apply([["B0GWSDDFFJ", "bestbuy", "https://evil.example/x", (now + 50) * 1000], ["B0GWSDDFFJ", "bestbuy", "http://www.bestbuy.com/x", (now + 51) * 1000], ["B0ZZZZZZZZ", "bestbuy", U, (now + 52) * 1000], ["x"], None], "test") == 0 and "/other/" in tg("bestbuy_hobbit")["url"])
ok("P6 a store the product had no page at gets it", app._pages_apply([["B0GWSDDFFJ", "target", "https://www.target.com/p/x/-/A-95082138", (now + 1) * 1000]], "test") == 1 and any("A-95082138" in t["url"] for t in app._targets_snapshot()))
# ---- favorites and sets between linked devices
matrix.set_fav("the hobbit|box", True); matrix.move_to_set("the hobbit|box", "Tolkien")
phonelink.MARKS_READ, phonelink.MARKS_APPLY = app._marks_read, app._marks_apply
s = phonelink._blank(); s["dev"] = "pc"; o = phonelink.post_obj(s)
ok("M1 the post to the linked devices carries them by product code", o.get("fv", {}).get("B0GWSDDFFJ", [0])[0] == 1 and o.get("mv", {}).get("B0GWSDDFFJ", [""])[0] == "Tolkien", (o.get("fv"), o.get("mv")))
s["code"] = phonelink.make_code()
phonelink.merge(s, {"d": "phone1", "r": "phone", "at": now, "items": [], "fv": {"B0GWSDDFFJ": [0, now + 5], "B07VQ2NF7D": [1, now]}, "mv": {"B0GWSDDFFJ": ["The Hobbit", now + 5]}})
ok("M2 what the phone chose later counts here", not matrix.is_fav("the hobbit|box") and matrix.is_fav("throne of eldraine|box") and matrix.moved_to("the hobbit|box") == "")
phonelink.merge(s, {"d": "phone1", "r": "phone", "at": now, "items": [], "fv": {"B07VQ2NF7D": [0, now - 999], "x": "odd", "B0GWSDDFFJ": [1, now + 99999]}, "mv": "odd"})
ok("M3 an older choice, a time from the future and odd data change nothing", matrix.is_fav("throne of eldraine|box") and not matrix.is_fav("the hobbit|box"))
matrix.move_to_set("the hobbit|box", "<b>Mine|x~2</b>"); ok("M4 a set's name is only words", "<" not in matrix.moved_to("the hobbit|box") and "|" not in matrix.moved_to("the hobbit|box"), matrix.moved_to("the hobbit|box")); matrix.move_to_set("the hobbit|box", "")
r = app._link_read(); ok("M5 the phones are told the set you see here", r["B0GWSDDFFJ"]["gs"] == "The Hobbit" and r["B0GWSDDFFJ"]["gy"] == "2026", r["B0GWSDDFFJ"].get("gs"))
# ---- fault reports
report.auto_on = lambda: True; sent = []; report.send_now = lambda title, put=None: (sent.append(title), (True, ""))[1]
F = {"l": []}; report.HEALTH = lambda: F["l"]; t = 1e9
def hours(n, words):
    global t
    for i in range(n):
        F["l"] = [w.replace("#", str(int(t / 60) % 5000)) for w in words]; report.health_once(now=t, background=False); t += 3600
hours(24, ["HotStock: no alert sign-up for # min"]); ok("F1 a fault that lasts a day is reported ONCE (until v173: every 2 hours)", len(sent) == 1, sent)
hours(3, ["HotStock: no alert sign-up for # min"]); ok("F2 ... and once more after a day", len(sent) == 2 and "lasted" in sent[1], sent[1:])
hours(1, []); ok("F3 gone for one hour only: nothing is said yet", len(sent) == 2)
hours(4, []); ok("F4 really over: said once", len(sent) == 3 and "over" in sent[2], sent[2:])
hours(6, []); ok("F5 ... and not again", len(sent) == 3)
hours(1, ["the PC has only 0.8 GB of free memory left"]); hours(1, []); hours(1, ["the PC has only 0.6 GB of free memory left"]); hours(1, []); hours(5, ["the PC has only 0.4 GB of free memory left"])
ok("F6 one that comes and goes is one fault", len(sent) == 4, sent[3:])
report._st.pop("faults", None); hours(3, ["the PC has only 0.4 GB of free memory left"]); ok("F7 a restart of the program does not report it anew", len(sent) == 4, sent[4:])
# ---- trackers
m = push_listener.manager(); B = {b["id"]: b for b in push_listener.BUILTIN}; m.trackers = list(B.values()); m._nosign = {}
none = {"perm": "granted", "subs": 0, "sw": 0}
for i in B: m._nosign_note(B[i], dict(none), now - 9999)
ok("T1 Discord never counts as 'no alert sign-up' (its alerts come from its open page); the two that need one still do", sorted(x[0] for x in m.nosign(now)) == ["HotStock", "TrackaLacker"], m.nosign(now))
class Pg:
    url = "https://www.hotstock.io/settings"
    def __init__(s, sub): s.sub, s.js, s.n = sub, [], 0
    def evaluate(s, js, a=None):
        s.js.append(js)
        if "OneSignal" in js: s.n = 1; return "asked its alert service"
        if "getSubscription" in js: return {"perm": "granted", "sw": 1 if s.sub else 0, "subs": 1 if (s.sub and (s.n or "tracka" in s.url)) else 0}
        return ""
    def wait_for_timeout(s, ms): pass
ev = {"steps": []}; res = {}
ok("T2 HotStock is signed up by its alert service's own call - no button", m._signup_direct(B["hotstock"], Pg(True), {}, ev, res, "HotStock") and res["ok"] and "alert list" in res["note"], res)
pg = Pg(True); pg.url = "https://www.trackalacker.com/"; res = {}
ok("T3 TrackaLacker signs itself up on its open front page", m._signup_direct(B["trackalacker"], pg, {}, {"steps": []}, res, "TrackaLacker") and res["ok"], res)
ok("T4 no sign-up there: said so, never claimed", m._signup_direct(B["hotstock"], Pg(False), {}, {"steps": []}, {}, "HotStock") is False)
calls = []; m._enable_signup = lambda tr, manual=False: calls.append(tr["id"]); m._visible = False
m._signup = {"hotstock": {"at": now - 200}}; m._signup_tries = {"hotstock": 6}; m._auto_enable(B["hotstock"], dict(none)); a1 = list(calls)
m._signup["hotstock"]["at"] = now - 7 * 3600; m._auto_enable(B["hotstock"], dict(none))
ok("T5 after six tries it goes on trying, every 6 hours (until v173: never again before a restart)", a1 == [] and calls == ["hotstock"], (a1, calls))
# ---- restocks: everybody at first sight
sig = []; amazon_buy._signal_one = lambda *a: sig.append(a) or "sent"
g = {"id": "gs1", "url": "https://www.gamestop.com/x/20036547.html", "max_price": 100.0}
ok("R1 first sight under the cap starts the checkouts", amazon_buy.first_sight(g, 99.99, now, "GameStop's own data") == "sent" and len(sig) == 1)
ok("R2 over the cap, without a price or without a cap: nothing starts", [amazon_buy.first_sight(g, 120.0, now, ""), amazon_buy.first_sight(g, None, now, ""), amazon_buy.first_sight(dict(g, max_price=None), 9.0, now, "")] == ["over cap"] * 3 and len(sig) == 1)
got = []; sweep.FIRST_SIGHT = lambda *a: got.append((time.time(), a)); page_at = []
def page(st, t): time.sleep(0.6); page_at.append(time.time()); return ("IN_STOCK", 99.99, "<html>")
sweep._gs_page = page; sweep._gs_pages = lambda *a: None
tiles = {"v": "OUT_OF_STOCK"}; sweep._fetch = lambda *a, **k: ("x", ""); sweep.parse_gamestop_tiles = lambda t: {"20036547": (tiles["v"], 99.99 if tiles["v"] == "IN_STOCK" else None, "Bundle")}
st = sweep._state("gamestop"); sweep.FRESH["gs1"] = {"status": "OUT_OF_STOCK", "price": None, "at": now, "seq": 1, "src": "", "text": "", "kind": "data"}
tiles["v"] = "IN_STOCK"; t0 = time.time(); sweep._gamestop(st, [g]); time.sleep(0.1)
ok("R3 GameStop: the checkouts start when its data says so, before its page was read (Dec 18: 21.6 s later)", len(got) == 1 and got[0][0] - t0 < 0.3 and page_at and page_at[0] - got[0][0] > 0.4, got and round(got[0][0] - t0, 3))
sweep._gamestop(st, [g]); time.sleep(0.1); ok("R4 ... once per restock", len(got) == 1)
# ---- Best Buy's own answer
bb = multibuy.bb_added; N = "6678107"; good = json.dumps({"cartCount": 1, "summaryItems": [{"skuId": N, "quantity": 1, "price": 455.88}]})
ok("B1 added, one piece, under the cap: the cart, with proof that it is the only one", bb({"status": 200, "text": good}, N, 460) == {"way": "cart", "why": "", "price": 455.88, "sole": True}, bb({"status": 200, "text": good}, N, 460))
ok("B2 over the cap: stop", bb({"status": 200, "text": good}, N, 400)["kind"] == "overcap")
ok("B3 not sellable: sold out, in Best Buy's words", bb({"status": 400, "text": '{"errorSummaries":[{"errorCode":"ITEM_NOT_SELLABLE","message":"Nope"}]}'}, N, 460) == {"way": "stop", "kind": "soldout", "why": "Best Buy did not add it: Nope"})
ok("B4 refused, broken or no answer: the product page", [bb(x, N, 460)["way"] for x in ({"status": 403, "text": ""}, {"status": 0, "text": "TypeError"}, None, {"status": 500, "text": "<html>"})] == ["page"] * 4)
ok("B5 another product's line is not taken for this one", bb({"status": 200, "text": good.replace(N, "1111111")}, N, 460, 450)["sole"] is False)
# ---- watch hours
import calendar
at = lambda h, mi=0: time.mktime(time.localtime()[:3] + (h, mi, 0, 0, 0, -1))
matrix.set_hours(True, 8 * 60, 23 * 60); ok("H1 day hours", [matrix.inside_hours(at(h)) for h in (7, 8, 22, 23)] == [False, True, True, False])
matrix.set_hours(True, 22 * 60, 6 * 60); ok("H2 hours over midnight", [matrix.inside_hours(at(h)) for h in (21, 22, 3, 6)] == [False, True, True, False])
matrix.set_hours(False, 0, 0); ok("H3 switched off: all day", matrix.inside_hours(at(3)))
matrix.set_hours(True, 8 * 60, 23 * 60); did = []; app.api_stop = lambda: (did.append("stop"), app.STATE.update(running=False, stopped_all=True)); app.api_start = lambda: did.append("start"); app.api_start_again = lambda: did.append("again")
app.STATE.update(running=True, stopped_all=False, hours_wait=False, hours_was=None)
seq = [app._hours_step(at(22)), app._hours_step(at(23, 1)), app._hours_step(at(23, 2)), app._hours_step(at(3)), app._hours_step(at(8, 1))]
ok("H4 it closes when they end, waits, and starts again by itself", seq == [None, "stop", None, None, "again"] and did == ["stop", "again"], (seq, did))
app.STATE.update(running=True, stopped_all=False, hours_wait=False, hours_was=None); did.clear(); app._hours_step(at(3)); ok("H5 started by you outside the hours: not closed again", did == [])
app.STATE.update(running=False, stopped_all=True, hours_wait=False); did.clear(); app._hours_step(at(7)); app._hours_step(at(9)); ok("H6 stopped by YOU: the hours do not start it", did == [])
matrix.set_hours(False, 0, 0)
# ---- snooze
matrix.snooze(True); ok("S1 snoozed: known until when", matrix.snoozed_until() > time.time() + 3 * 3600 - 5); matrix.snooze(False); ok("S2 over", matrix.snoozed_until() == 0)
# ---- looks by age
predict._S.update(at=time.time() + 9999, events={})
e, h = tg("amazon_eld"), tg("amazon_hobbit"); ok("A1 a 2019 set gets 1/8 of the looks of a set of this year, never none", hotness.age_share(h) == 1.0 and hotness.age_share(e) == 0.125)
predict._S["events"] = {"amazon_eld": [time.time() - 23 * 3600]}; a = hotness.age_share(e); predict._S["events"] = {"amazon_eld": [time.time() - 25 * 3600]}; ok("A2 restocked: full looks for 24 hours, then back by itself", a == 1.0 and hotness.age_share(e) == 0.125)
# ---- the start file
d = tempfile.mkdtemp(); open(os.path.join(d, "start_app.bat"), "w").write("@echo off\npy app.py\npause\n"); import export
r = keeper.start_file(d, export.START_BAT); b = open(os.path.join(d, "start_app.bat"), "rb").read()
ok("K1 an old start file is replaced, the old one kept", r == "new" and b.count(b"\r\n") == b.count(b"\n") > 10 and b"pause\n" in open(os.path.join(d, "start_app_old.bat"), "rb").read())
ok("K2 the current one is left alone", keeper.start_file(d, export.START_BAT) == "same")
# ---- installs that are never left half done, and a broken browser library put back
import browser_fetch as bf, subprocess, psutil, lifeline
os.chdir(d); ran = []
bf._stamp("camoufox"); os.environ.pop("RK_NO_ENGINE_INSTALL", None); mt = bf._module_there; bf._module_there = lambda n: True
bf.INSTALLS["camoufox"].update(state="not installed yet", tried=False)
ok("P1 a part put in place this week is not installed again at the next start", bf.start_engine_install("camoufox") is False and bf.INSTALLS["camoufox"]["state"] == "ready")
json.dump({"camoufox": time.time() - 8 * 86400}, open(bf.INSTALL_STAMP, "w")); bf.INSTALLS["camoufox"].update(state="not installed yet", tried=False)
ok("P2 after a week it is brought up to date", bf.start_engine_install("camoufox", runner=lambda c: (ran.append(c), (0, ""))[1]) is True); time.sleep(0.5)
ok("P3 ... with the built-in browser its library then asks for", ran[-1][:4] == ["-m", "playwright", "install", "chromium"] and len(ran) == 3, ran)
have = [False]; ran.clear(); lg = []
ok("P4 a broken browser library is put back", bf.mend_library(lg.append, lambda c: (ran.append(c), have.__setitem__(0, True), (0, ""))[2], lambda n: have[0]) is True and ran[0][:4] == ["-m", "pip", "install", "--force-reinstall"] and "back" in lg[-1])
ok("P5 a whole one is left alone", bf.mend_library(lg.append, lambda c: 1 / 0, lambda n: True) is False)
bf._module_there = mt
open("slow.py", "w").write("import time,sys\ntime.sleep(4)\nopen('done.txt','w').write('1')\n")
par = subprocess.Popen([sys.executable, "-c", f"import sys,os;sys.path.insert(0,{os.path.dirname(os.path.abspath(bf.__file__))!r});import browser_fetch as b;b.run_unbroken(['slow.py','-m pip'+' install'])"], cwd=d)
time.sleep(2.5); n_ = keeper.end_tree(par.pid); time.sleep(0.5); gone = not keeper.alive(par.pid) or psutil.Process(par.pid).status() == "zombie"; time.sleep(4)
ok("P6 the program ended in the middle of an install: the install finishes by itself", gone and os.path.exists("done.txt"), (n_, gone))
class KK(keeper.Keeper):
    def __init__(s): s.folder = d
json.dump({"pid": os.getpid() + 1, "at": time.time()}, open(keeper.PRESSED, "w"))
ok("P7 a button pressed on the new copy's page: the older helper stops", KK().pressed_since(time.time() - 5) and not KK().pressed_since(time.time() + 5))
print("ALL PASS" if all(out) else "SOME FAILED", f"{sum(out)}/{len(out)}"); os._exit(0 if all(out) else 1)
