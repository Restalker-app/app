import sys,os,http.server,threading,tempfile,time
P=sys.argv[1]; sys.path.insert(0,P); os.chdir(tempfile.mkdtemp())
for k in ("https_proxy","HTTPS_PROXY","http_proxy","HTTP_PROXY"): os.environ.pop(k,None)
import push_listener as pl
PAGE=b"""<title>Settings</title><script>localStorage.setItem('login','yes'); if(!localStorage.stuck_set){localStorage.stuck_set='1';localStorage.setItem('onesignal-notification-prompt','x');
const q=indexedDB.open('ONE_SIGNAL_SDK_DB',99);q.onupgradeneeded=()=>q.result.createObjectStore('stuck');const z=indexedDB.open('site_db',1);z.onupgradeneeded=()=>z.result.createObjectStore('a');}
window.OneSignal={registerForPushNotifications:async()=>{ /* the service: its old database (version 99) makes it fail, as on his PC */
 await new Promise((r,j)=>{const q=indexedDB.open('ONE_SIGNAL_SDK_DB',5);q.onsuccess=()=>{q.result.close();r()};q.onerror=()=>j(new Error('Timeout'))}); window.signed=1; }, push:f=>f()};</script>Settings Log out"""
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(s): s.send_response(200); s.send_header("Content-Type","text/plain" if "robots" in s.path else "text/html"); s.send_header("Set-Cookie","sid=1; Max-Age=99999"); s.end_headers(); s.wfile.write(b"ok" if "robots" in s.path else PAGE)
    def log_message(s,*a): pass
S=http.server.ThreadingHTTPServer(("127.0.0.1",0),H); threading.Thread(target=S.serve_forever,daemon=True).start(); U=f"http://127.0.0.1:{S.server_address[1]}"
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    cx=pw.chromium.launch_persistent_context(tempfile.mkdtemp(),executable_path="/opt/pw-browsers/chromium",headless=True)
    m=pl.manager(); m._ctx=cx; logs=[]; m.log_fn=logs.append
    real=m._page_probe
    def probe(pg):
        try: s=pg.evaluate("window.signed||0")
        except Exception: s=0
        return {"perm":"granted","subs":s,"sw":0}
    m._page_probe=probe
    t=dict(next(b for b in pl.BUILTIN if b["id"]=="hotstock"),push_hosts=["127.0.0.1"],enable_url=U+"/settings",feed_url=U)
    r=[]
    for i in range(4): r.append(m._enable_signup(t)["ok"])
    pg=cx.new_page(); pg.goto(U+"/robots.txt"); st=pg.evaluate("(async()=>({login:localStorage.login,mark:localStorage['onesignal-notification-prompt']||null,dbs:(await indexedDB.databases()).map(d=>d.name+d.version),cookie:document.cookie}))()")
    print(r,st); ok=r==[False,False,False,True] and st["login"]=="yes" and not st["mark"] and "site_db1" in st["dbs"] and "ONE_SIGNAL_SDK_DB5" in st["dbs"] and "sid=1" in st["cookie"]
    print("PASS" if ok else "FAIL","H1 a stuck alert service is cleared after three failed tries and signed up; the sign-in stays"); print("\n".join(l[:230] for l in logs if "cleared" in l or "OK" in l)); os._exit(0 if ok else 1)
