import sys,os,tempfile,json,time,threading,http.server; P=os.path.abspath(sys.argv[1]); sys.path.insert(0,P); os.chdir(tempfile.mkdtemp())
import app,home,matrix; CAT=json.load(open('/home/claude/work/cat/catalog_new.json')); OLD=json.loads(json.dumps(CAT)); OLD["products"]=OLD["products"][:35]; S={"d":OLD,"n":0,"full":0,"down":False}
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(s):
        S["n"]+=1
        if S["down"]: s.send_response(503); s.end_headers(); return
        b=json.dumps(S["d"]).encode(); tag='"%d"'%len(b)
        if s.headers.get("If-None-Match")==tag: s.send_response(304); s.end_headers(); return
        S["full"]+=1; s.send_response(200); s.send_header("ETag",tag); s.send_header("Content-Length",str(len(b))); s.end_headers(); s.wfile.write(b)
    def log_message(s,*a): pass
sv=http.server.ThreadingHTTPServer(("127.0.0.1",0),H); threading.Thread(target=sv.serve_forever,daemon=True).start(); home.RAW=f"http://127.0.0.1:{sv.server_port}/"; home.FORWARD=f"http://127.0.0.1:{sv.server_port}/f/"
app.log=lambda *a,**k:None; app.thumbs.request=lambda k:None; ok=bad=0
def T(n,v,x=""):
    global ok,bad; ok+=bool(v); bad+=not v; print("PASS" if v else "FAIL",n,x)
real=time.sleep; app.time=type("t",(),{k:staticmethod(getattr(time,k)) if callable(getattr(time,k)) and not isinstance(getattr(time,k),type) else getattr(time,k) for k in dir(time) if not k.startswith("__")}); app.time.sleep=staticmethod(lambda s: real(min(s,.05) if s==90 else s))
c=app.app.test_client(); hdr={"Host":"127.0.0.1:5000"}; get=lambda q="": c.get("/api/newproducts"+q,headers=hdr).get_json()
threading.Thread(target=app._central_watch,daemon=True).start(); real(1); T("nothing new: no button",get()["n"]==0,S)
S["d"]=CAT; t=time.time(); real(.2)
if hasattr(app,"_central_at"): app._central_at["t"]-=60
get("?look=1"); 
while time.time()-t<8 and not get()["n"]: real(.05)
T("the list has grown and somebody looks at the window: the button is there within 3 s",get()["n"]>=5 and time.time()-t<3,f'{time.time()-t:.1f} s, offers {get()["n"]}')
f=S["full"]
for i in range(6):
    if hasattr(app,"_central_at"): app._central_at["t"]-=60
    get("?look=1"); real(.15)
T("looking again and again: asked, but the file itself is not sent again",S["full"]==f,(S["n"],S["full"]))
n=S["n"]; [get("?look=1") for _ in range(50)]; real(.3); T("50 looks in a second: at most one question",S["n"]-n<=1,S["n"]-n)
t=time.time(); r=c.post("/api/newproducts",json={"op":"add"},headers=hdr).get_json(); T("pressing the button adds them at once",r["ok"] and time.time()-t<3,f'{time.time()-t:.1f} s: {r["msg"][:90]}'); T("... and the button is gone",get()["n"]==0)
S["down"]=True
if hasattr(app,"_central_at"): app._central_at["t"]-=60
get("?look=1"); real(.5); T("the list cannot be reached: nothing breaks, no false button",get()["n"]==0); print(ok,"pass",bad,"fail"); os._exit(0)
