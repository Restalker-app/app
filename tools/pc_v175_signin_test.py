"""v175: the tracker sign-in window opens at once while the alert browser is busy, stays when pressed again, and the alerts come back.
usage: python3 pc_v175_signin_test.py <program folder>"""
import sys, os, time, threading, tempfile, http.server, shutil
P=os.path.abspath(sys.argv[1]); sys.path.insert(0,P); W=tempfile.mkdtemp(); os.chdir(W); os.environ["RK_CHROME_HEADLESS"]="1"
for k in ("https_proxy","HTTPS_PROXY","http_proxy","HTTP_PROXY"): os.environ.pop(k,None)
import push_listener as pl
pl.RealChromeFetcher.candidates=staticmethod(lambda *a,**k:["/opt/pw-browsers/chromium"])
class H(http.server.BaseHTTPRequestHandler):           # a tracker's site that answers slowly (as a busy PC sees it)
    def do_GET(self): time.sleep(6); self.send_response(200); self.send_header("Content-Type","text/html"); self.end_headers(); self.wfile.write(b"<title>Sign in</title><button>Enable notifications</button>")
    def log_message(self,*a): pass
s=http.server.ThreadingHTTPServer(("127.0.0.1",0),H); threading.Thread(target=s.serve_forever,daemon=True).start(); U=f"http://127.0.0.1:{s.server_address[1]}/"
T=[dict(t, active=True, feed_url=U, enable_url=U, keep_open_url=U, setup_urls=[U]) for t in pl.BUILTIN if t["id"]!="discord"]
logs=[]; m=pl.manager(); m.configure(T,[], "e.csv", lambda x: logs.append(x), None); m.set_recording(True)
t=time.time()
while not m.snapshot().get("connected") and time.time()-t<60: time.sleep(.1)
print("listening after %.1f s"%(time.time()-t)); r=[]
for wait in (0.3, 4, 11):
    time.sleep(wait); t=time.time(); m.request("setup", urls=[U]); m.request("setup", urls=[U])
    while not m.snapshot().get("setup_open") and time.time()-t<120: time.sleep(.05)
    a=time.time()-t; time.sleep(3); p0=m._setup_proc.pid if m._setup_proc else None; m.request("setup", urls=[U]); time.sleep(3); same=m._setup_proc is not None and m._setup_proc.pid==p0
    t=time.time(); m.request("probe")
    while not m.snapshot().get("connected") and time.time()-t<90: time.sleep(.1)
    r.append((round(a,1), same, round(time.time()-t,1)))
print("window open after / still the same window when pressed again / listening again after:", r, "| faults told:", [l for l in logs if "problem" in l][:3])
ok = True
for n, c in (("S1 the sign-in window is open within 6 s, whatever the alert browser is doing", all(x[0] <= 6 for x in r)), ("S2 pressed again: the same window stays (nothing typed is lost)", all(x[1] for x in r)),
             ("S3 Done: the alerts are heard again within 15 s", all(x[2] <= 15 for x in r)), ("S4 closing it on purpose is not told as a fault", not [l for l in logs if "problem" in l])):
    ok &= bool(c); print(("PASS " if c else "FAIL ") + n, flush=True)
pl.stop_browser(); os._exit(0 if ok else 1)
