"""HotStock's alert sign-up, looked at from the inside, on a real Windows PC (publishes nothing). usage: hs_probe.py <folder> <zip>"""
import sys, os, time, json, zipfile, re, threading
F, Z = os.path.abspath(sys.argv[1]), sys.argv[2]
os.makedirs(F, exist_ok=True); zipfile.ZipFile(Z).extractall(F)
root = next(d for d, _, fs in os.walk(F) if "push_listener.py" in fs)
os.chdir(root); sys.path.insert(0, root)
import push_listener as pl
from playwright.sync_api import sync_playwright
T0 = time.time()
def say(*a): print(f"[{time.time()-T0:6.1f}]", *a, flush=True)
from browser_fetch import RealChromeFetcher
c = RealChromeFetcher.candidates(); say("browsers:", c)
def start(exe, prof, port, extra=()):
    import subprocess
    pl.preallow_notifications(prof, ["hotstock.io"])
    args = [exe, f"--remote-debugging-port={port}", f"--user-data-dir={prof}", "--no-first-run", "--no-default-browser-check", "--window-position=-32000,-32000", "--window-size=1200,850",
            "--disable-session-crashed-bubble", "--hide-crash-restore-bubble", "--disable-renderer-backgrounding", "--disable-background-timer-throttling", "--disable-backgrounding-occluded-windows",
            "--rk-store=alerts", "--mute-audio", "--disable-back-forward-cache", *extra, "about:blank"]
    p = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(6); return p
def watch(ctx, tag):
    def resp(r):
        u = r.url
        if "onesignal.com" in u or "OneSignal" in u or "useNotif" in u or "pushNotif" in u:
            h = r.headers; q = re.sub(r"[0-9a-f-]{36}", "<id>", u.split("?")[1])[:60] if "?" in u else ""
            body = ""
            if "/sync/" in u:
                try: b = r.body(); body = f" BODY {len(b)} bytes {b[:70]!r}"
                except Exception as e: body = " BODY? " + str(e).splitlines()[0][:80]
            say(tag, r.status, r.request.method, u.split("?")[0][:110], q, "| type", h.get("content-type"), "| cache", h.get("cf-cache-status"), h.get("cache-control"), "| from worker", r.from_service_worker, body)
    ctx.on("response", resp)
    ctx.on("requestfailed", lambda r: say(tag, "FAILED", r.url[:100], r.failure) if "onesignal" in r.url.lower() else None)
    ctx.on("weberror", lambda e: say(tag, "PAGE ERROR", str(e.error)[:400]))
def one(ctx, tag, url="https://www.hotstock.io/settings", call=True):
    pg = ctx.new_page()
    try: pg.goto(url, wait_until="domcontentloaded", timeout=40000)
    except Exception as e: say(tag, "goto", str(e).splitlines()[0][:100])
    pg.wait_for_timeout(8000)
    say(tag, "page", pg.url, "probe", pl.Manager._page_probe(None, pg))
    say(tag, "OneSignal:", pg.evaluate("() => { const O = window.OneSignal; return O ? (Array.isArray(O) ? 'a list of ' + O.length + ' waiting calls' : 'loaded, version ' + (O._VERSION || '?') + ', config ' + (O.config ? Object.keys(O.config).length + ' parts' : 'NONE') + ', init ' + O._initCalled + ' ' + O.initialized) : 'none' }"))
    if call:
        t = time.time(); r = pg.evaluate(pl.SIGNUP_CALL_JS); say(tag, "call:", r, f"{time.time()-t:.1f} s")
        for _ in range(12):
            q = pl.Manager._page_probe(None, pg)
            if q.get("subs"): break
            pg.wait_for_timeout(1000)
        say(tag, "after:", q)
    return pg
with sync_playwright() as pw:
    for i, exe in enumerate(c[:2]):
        prof = os.path.join(F, f"prof{i}"); port = 9333 + i; n = os.path.basename(exe)
        p = start(exe, prof, port)
        try:
            br = pw.chromium.connect_over_cdp(f"http://127.0.0.1:{port}", timeout=60000); ctx = br.contexts[0]; watch(ctx, n)
            say(n, "version", br.version)
            one(ctx, n + " A fresh /settings").close()
            one(ctx, n + " B again, signed up already", call=False).close()
            cd = ctx.new_cdp_session(ctx.pages[0] if ctx.pages else ctx.new_page())
            cd.send("Storage.clearDataForOrigin", {"origin": "https://www.hotstock.io", "storageTypes": "service_workers,cache_storage,indexeddb,local_storage"})
            k = one(ctx, n + " C cleared, front page kept open", url="https://www.hotstock.io/us", call=False)
            one(ctx, n + " D cleared, /settings beside it").close()
            ck = [(x["domain"], x["name"]) for x in ctx.cookies() if "onesignal" in x["domain"] or "hotstock" in x["domain"]]
            say(n, "cookies:", ck)
        except Exception as e: say(n, "ERROR", str(e)[:300])
        finally:
            try: p.kill()
            except Exception: pass
