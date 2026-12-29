import sys, os, re
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "hs_probe2.py")).read()
head = src[:src.index('for mode in ("off", "sync", "all"):')]
exec(compile(head, "head", "exec"))
import requests
SYNC = re.compile(r"^https://onesignal\.com/api/v1/sync/([0-9a-f-]{36})/web\?callback=(\w+)"); WORK = re.compile(r"^https://cdn\.onesignal\.com/sdks/OneSignalSDKWorker\.js"); STY = re.compile(r"^https://(cdn\.)?onesignal\.com/sdks/OneSignalSDKStyles")
COPY = {}
def get(u):
    if u not in COPY:
        r = requests.get(u, timeout=20, headers={"User-Agent": "Mozilla/5.0"}); say("the program itself asked", u[:90], r.status_code, len(r.content)); COPY[u] = r.text
    return COPY[u]
def cure(ctx):
    def sync(route):
        m = SYNC.match(route.request.url); body = get(f"https://onesignal.com/api/v1/sync/{m[1]}/web?callback=__jp0")
        body = re.sub(r"__jp0(?=\()", m[2], body, count=1); say("   settings handed to the page"); route.fulfill(status=200, content_type="text/javascript; charset=utf-8", body=body)
    def work(route):
        say("   helper file handed over"); route.fulfill(status=200, content_type="application/javascript", body=get("https://cdn.onesignal.com/sdks/OneSignalSDKWorker.js"))
    ctx.route(SYNC, sync); ctx.route(WORK, work)
for mode, rounds in (("sync", 1), ("all", 2)):
    open(MODE, "w").write(mode); pl.PROFILE = os.path.join(F, "cure_" + mode)
    for i in range(rounds):
        m = pl.Manager(); m._log = lambda s: say(mode, i, s[:300]); m._push_trackers = lambda: [hs]
        try:
            m._connect(); cure(m._ctx)
            if i == 0:
                r = m._enable_signup(hs); say(mode, "RESULT ok =", r["ok"], "|", r["note"])
            pg = m._ctx.new_page(); pg.goto("https://www.hotstock.io/us"); pg.wait_for_timeout(4000); say(mode, i, "PROBE", m._page_probe(pg))
            say(mode, i, "endpoint", pg.evaluate("async()=>{const o=[];for(const r of await navigator.serviceWorker.getRegistrations()){const s=await r.pushManager.getSubscription();o.push([(r.active||{}).scriptURL&&r.active.scriptURL.slice(0,60),(r.active||{}).state,s&&new URL(s.endpoint).host])}return o}"))
        except Exception as e: say(mode, i, "ERROR", str(e)[:400])
        m._disconnect(); m._kill_chrome_tree(m._proc); time.sleep(3)
px.kill()
