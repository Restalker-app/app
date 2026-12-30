"""How long Amazon takes to send the FIRST byte, for each way in, with and without a program that opens https traffic. Anonymous, nothing bought, few requests."""
import os,sys,time,subprocess,tempfile,statistics as S
from playwright.sync_api import sync_playwright
W=tempfile.mkdtemp(); CH=r"C:\Program Files\Google\Chrome\Application\chrome.exe"; A="B0GXC89N66"
WAYS=[("product page","https://www.amazon.com/dp/"+A),("product page, amazon as seller","https://www.amazon.com/dp/"+A+"?m=ATVPDKIKX0DER&psc=1"),("offers list","https://www.amazon.com/gp/product/ajax/aodAjaxMain/?asin="+A+"&pc=dp"),("small page (robots)","https://www.amazon.com/robots.txt")]
mt=None
def flt():
    global mt
    d=os.path.join(W,"mt"); os.makedirs(d,exist_ok=True); mt=subprocess.Popen([sys.executable,"-c","from mitmproxy.tools.main import mitmdump; mitmdump()","-q","-p","8899","--set","confdir="+d]); time.sleep(12)
def go(name,args,proxy):
    with sync_playwright() as pw:
        c=pw.chromium.launch_persistent_context(os.path.join(W,name),executable_path=CH,headless=False,ignore_https_errors=proxy,args=["--window-position=-32000,-32000"]+args); pg=c.new_page(); pg.goto("https://www.amazon.com/robots.txt"); R={}
        for r in range(6):
            for w,u in WAYS:
                try:
                    pg.goto(u,wait_until="domcontentloaded",timeout=40000)
                    n=pg.evaluate("()=>{const n=performance.getEntriesByType('navigation')[0];return [n.responseStart,n.responseEnd,n.domInteractive,n.encodedBodySize,(document.title||'').slice(0,40)]}"); R.setdefault(w,[]).append(n)
                except Exception as e: R.setdefault(w,[]).append([None,None,None,0,str(e)[:60]])
                time.sleep(1.5)
        for w,_ in WAYS:
            ok=[x for x in R[w] if x[0]]
            print("ROW",name,"|",w,"| first byte",round(S.median(x[0] for x in ok)/1000,2) if ok else None,"s | whole text",round(S.median(x[1] for x in ok)/1000,2) if ok else None,"| read",round(S.median(x[2] for x in ok)/1000,2) if ok else None,"| kB",round(S.median(x[3] for x in ok)/1000) if ok else None,"| n",len(ok),"|",R[w][-1][4],flush=True)
        c.close()
go("plain",[],False); flt(); go("filter",["--proxy-server=http://127.0.0.1:8899","--ignore-certificate-errors"],True); mt.kill()
