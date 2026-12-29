import sys,os,time,socket,threading,json,tempfile
P=sys.argv[1]; sys.path.insert(0,P); os.chdir(tempfile.mkdtemp())
for k in ("https_proxy","HTTPS_PROXY","http_proxy","HTTP_PROXY"): os.environ.pop(k,None)
import push_listener as pl
if hasattr(pl,"CONNECT_MS"): pl.CONNECT_MS=3000
s=socket.socket(); s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1); s.bind(("127.0.0.1",pl.PORT)); s.listen(20); hung=[]
def serve():
    while True:
        try: c,_=s.accept()
        except Exception: return
        def one(c):
            d=c.recv(4000).decode("latin1")
            if "/json/version" in d:
                b=json.dumps({"Browser":"Chrome/1","webSocketDebuggerUrl":f"ws://127.0.0.1:{pl.PORT}/devtools/browser/x"}); c.sendall(f"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: {len(b)}\r\nConnection: close\r\n\r\n{b}".encode()); c.close()
            else: hung.append(c)                      # the browser is there and does not respond
        threading.Thread(target=one,args=(c,),daemon=True).start()
threading.Thread(target=serve,daemon=True).start()
logs=[]; m=pl.manager(); m.configure([t for t in pl.BUILTIN if t["id"]=="trackalacker"],[], "e.csv", logs.append, None); t=time.time(); m.set_recording(True)
while time.time()-t<20 and not any("started again" in l for l in logs): time.sleep(.1)
el=time.time()-t; ok=any("started again" in l for l in logs) and el<9
print("PASS" if ok else "FAIL","C1 an alert browser that hangs is replaced at its first hang, not after two waits of three minutes | %.1f s"%el, logs[-1:]); os._exit(0 if ok else 1)
