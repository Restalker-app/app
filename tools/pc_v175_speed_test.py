"""v175: the likely hours, the sprint, invitations, the offer-number rule and its record. usage: python3 pc_v175_speed_test.py <program folder>"""
import sys, os, tempfile, time, random, csv
from datetime import datetime, timezone
P = os.path.abspath(sys.argv[1]); sys.path.insert(0, P); os.chdir(tempfile.mkdtemp())
import predict, sweep, page_facts, stock_detect, multibuy, amazon_buy, hotness
R = []
def say(n, ok, more=""):
    R.append(bool(ok)); print(("PASS " if ok else "FAIL ") + n + (f"  | {str(more)[:260]}" if more != "" else ""), flush=True)
random.seed(4); now = time.time(); mid = time.mktime(time.localtime(now)[:3] + (0, 0, 0, 0, 0, -1))
def hist(share, n=70, start=9.25, days=34):
    out = []
    while len(out) < n:
        h = start + random.random() * 5 if random.random() < share else random.random() * 24
        t = mid - random.randint(1, days) * 86400 + h * 3600
        if t < now: out.append(t)
    return sorted(out)
def put(rows):
    with open("ground_truth.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["ts", "id", "kind"])
        for t, p in sorted(rows): w.writerow([datetime.fromtimestamp(t, timezone.utc).isoformat(), p, "RESTOCK"])
A = [(t, "amazon_hobbit") for t in hist(.55)]
put(A); predict.refresh(force=True); h = predict._HOURS.get("amazon")
say("P1 restocks that cluster between 9:15 and 14:15: the hours are learnt and used", h and h["on"] and abs(h["start"] - 9.25) < 2, h)
noon = mid + 12 * 3600; night = mid + 3 * 3600
say("P2 noon is a likely hour, 3 at night is not", predict.likely("amazon", noon) and not predict.likely("amazon", night))
bad = 0
for i in range(40):
    x = predict._learn_hours(hist(0.0)); bad += x["on"]
say("P3 restocks at any hour: the hours are not used (a few of 40 by chance)", bad <= 3, f"{bad} of 40"); say("P4 too few restocks: not used", not predict._learn_hours(hist(.9, 20))["on"])
say("P5 another store's hours stay its own", not predict.likely("walmart", noon))
# the sprint
rows = [{"id": "amazon_hobbit", "url": "https://www.amazon.com/dp/B0GWSDDFFJ", "active": True, "max_price": 455.88}]
sweep._rows = lambda s: rows; sweep._shopping = lambda t: True; sweep.log = lambda *a: None
class Pace: pass
pc = Pace(); pc.floor = 4.0; pc.calm = 4.0; pc.blocks = 0
real = predict.recent, predict.likely
def st(rec, lik): predict.recent = lambda *a: rec; predict.likely = lambda *a: lik; sweep._SPRINT.update(at=0.0, on=False, off_until=0.0)
st(False, False); say("S1 an ordinary hour: the usual fastest pace", not sweep.sprint("amazon")); sweep._sprint_pace("amazon", pc, 4.0); say("S2 ... 4 s", pc.floor == 4.0)
st(False, True); say("S3 a likely hour: harder looks", sweep.sprint("amazon")); sweep._sprint_pace("amazon", pc, 4.0); say("S4 ... down to 2.5 s, walked there in its own steps", pc.floor == 2.5 and pc.calm == 4.0)
say("S5 other stores never", not sweep.sprint("walmart") and not sweep.sprint("bestbuy"))
sweep._sprint_refused("amazon"); sweep._sprint_pace("amazon", pc, 4.0); say("S6 one refusal ends it for 24 hours: back to 4 s at once", not sweep.sprint("amazon") and pc.floor == 4.0 and pc.calm >= 4.0 and sweep._SPRINT["off_until"] - time.time() > 23.9 * 3600)
sweep._SPRINT["at"] = 0; say("S7 ... still off 23 hours later, on again after 25", not sweep.sprint("amazon", time.time() + 23 * 3600) and sweep.sprint("amazon", time.time() + 25 * 3600))
st(True, False); say("S8 within 2 hours of a restock too", sweep.sprint("amazon") and "restocked" in sweep._SPRINT["why"]); say("S9 told in the diagnostics", "ON now" in sweep.sprint_text(), sweep.sprint_text())
predict.recent, predict.likely = real
# invitations
told = []; page_facts.TELL_INVITE = lambda u, a: told.append(a); U = "https://www.amazon.com/dp/B0GWSDDFFJ"
pg = lambda box, rest="": f"<html><body><span id=productTitle>The Hobbit</span><div id=desktop_buybox>{box}</div><div id=reviews>{rest}</div></body></html>"
stock_detect.detect_availability(pg("Available by invitation. Request invitation"), U); stock_detect.detect_availability(pg("Request an invitation"), U)
say("I1 Amazon offers an invitation: told once", told == ["B0GWSDDFFJ"], told)
n = len(told); stock_detect.detect_availability(pg("Currently unavailable", "I got it by invitation only, request invitation"), "https://www.amazon.com/dp/B000000001"); say("I2 a review that speaks of invitations is not one", len(told) == n)
stock_detect.detect_availability(pg("Your invitation was requested. Request invitation"), "https://www.amazon.com/dp/B000000002"); say("I3 already asked for: nothing told", len(told) == n)
stock_detect.detect_availability(pg("Request invitation"), "https://www.walmart.com/ip/5"); say("I4 other stores' pages: nothing", len(told) == n)
page_facts.INVITES.clear(); page_facts._inv_loaded = False; stock_detect.detect_availability(pg("Request invitation"), U); say("I5 the program started again: not told again within a week", len(told) == n, told)
# the offer number
k = [x for x in ("chrome", "edge", "firefox", "stealth", "camoufox") if multibuy.direct_wanted(x)]; say("O1 one browser tries Amazon's checkout by the offer's number, the others open the page", k == ["stealth"], k)
multibuy._direct["ok"] = 3; k = [x for x in ("chrome", "edge", "firefox", "stealth", "camoufox") if multibuy.direct_wanted(x)]; say("O2 proven three times: three do, never all", len(k) == 3 and "edge" not in k and "firefox" not in k, k); multibuy._direct["ok"] = 0
tt = time.time; clock = [now]; amazon_buy.time = type("T", (), {"time": staticmethod(lambda: clock[0]), "strftime": staticmethod(time.strftime), "localtime": staticmethod(time.localtime), "sleep": staticmethod(time.sleep)})
for dt, oid in ((0, "aaa%2B"), (5, "aaa%2B"), (60, "aaa+"), (7200, "aaa+"), (9000, "bbb")): clock[0] = now + dt; amazon_buy.list_hint("B0GWSDDFFJ", 455.88, oid=oid)
x = amazon_buy.oid_text(); say("O3 each restock's number is recorded as a short mark, the number itself never", "2 different in 3 restocks" in x and "aaa" not in x and "aaa" not in open("offer_marks.json").read(), x)
h = predict.history_text({"amazon_hobbit": "The Hobbit Collector Booster Box", "amazon_x": "Nothing"}); say("H1 the report carries every restock of the last 35 days for the products set to Buy", h.count(":") > 60 and "Hobbit" in h and "Nothing" not in h, h[:200])
import app; app._targets_snapshot = lambda: rows; amazon_buy.wanted = lambda a: True
import io; b = io.StringIO(); app._diag_build(b); tx = b.getvalue(); say("H2 ... in the diagnostics, with the offer numbers, invitations and the harder looks", all(w in tx for w in ("restocks of the last 35 days", "Amazon's own offer numbers", "Amazon invitations")) and "likely hours" in predict.report_text(), [w for w in ("restocks of the last 35 days", "Amazon's own offer numbers", "Amazon invitations") if w not in tx])
print(f"{sum(R)} of {len(R)} passed"); os._exit(0 if all(R) else 1)
