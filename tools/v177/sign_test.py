# a real https page behind a certificate of our own (= what a scanning program shows) and the normal way
import sys,os,tempfile,ssl,http.server,threading,subprocess; sys.path.insert(0,sys.argv[1]); os.chdir(tempfile.mkdtemp())
import multibuy as m
subprocess.run('openssl req -x509 -newkey rsa:2048 -nodes -keyout k.pem -out c.pem -days 2 -subj "/CN=NordVPN Threat Protection/O=Nord" -addext "subjectAltName=DNS:localhost"',shell=True,capture_output=True)
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(s): s.send_response(200); s.end_headers(); s.wfile.write(b'<h1>x</h1>')
    def log_message(s,*a): pass
h=http.server.ThreadingHTTPServer(('127.0.0.1',0),H); c=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); c.load_cert_chain('c.pem','k.pem'); h.socket=c.wrap_socket(h.socket,server_side=True); threading.Thread(target=h.serve_forever,daemon=True).start()
from playwright.sync_api import sync_playwright
print(m.signer_text())
for kind in ('chromium','firefox'):
    with sync_playwright() as p:
        try: b=getattr(p,kind).launch(); 
        except Exception as e: print(kind,'not here'); continue
        pg=b.new_context(ignore_https_errors=True).new_page(); m.SIGNERS.clear(); u=f'https://localhost:{h.server_port}/'; r=pg.goto(u,wait_until='commit'); m.note_signer(u,r); print(kind,'->',m.signer_text()); m.note_signer(u,None); m.note_signer('bad',r); b.close()
m.SIGNERS.clear(); m.SIGNERS['www.amazon.com']=('DigiCert Global CA G2',1); print(m.signer_text())
