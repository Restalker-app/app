import sys,os,tempfile,json,threading,time; sys.path.insert(0,sys.argv[1]); os.chdir(tempfile.mkdtemp())
import app,relay
from werkzeug.serving import make_server
ok=bad=0
def T(n,v,x=''):
    global ok,bad; ok+=bool(v); bad+=not v; print('PASS' if v else 'FAIL',n,x,flush=True)
cat=json.load(open('/home/claude/work/cat/catalog_new.json')); app.log=lambda *a,**k:None; app.thumbs.request=lambda k:None
import home; home.fetch=lambda *a,**k: json.dumps(cat)
rows=[dict(id='a',url='https://www.amazon.com/dp/B0HNTNV94J',match_name='Nauctis Collector Booster Box',kind='box',max_price=350,active=True),dict(id='b',url='https://www.amazon.com/dp/B000000001',match_name='Zed Tin Box Set',kind='box',max_price=30,active=True),dict(id='c',url='https://www.target.com/p/x/-/A-12345678',match_name='Only Target Bundle',kind='bundle',max_price=30,active=True)]
cfg=app.load(app.TARGETS_PATH,'targets'); cfg['targets']=rows; app.save(app.TARGETS_PATH,cfg); K={r['id']:app.matrix.key_of(r) for r in rows}
c=app.app.test_client(); H={'Host':'127.0.0.1:5000'}; P=lambda i: c.get('/api/product?key='+K[i].replace('|','%7C').replace(' ','%20'),headers=H).get_json()
T('list not read yet: nothing is offered',P('b')['sug'] is None); app._fetch_central_list()
T('on the list: nothing to suggest',P('a')['sug'] is None); T('no Amazon page: nothing to suggest',P('c')['sug'] is None); T('not on the list: can be suggested',P('b')['sug']=='ask')
sent=[]; ans=[None]; relay._call=lambda m,p,b=None,**k: (sent.append((p,b)),ans[0])[1]
srv=make_server('127.0.0.1',5987,app.app,threaded=True); threading.Thread(target=srv.serve_forever,daemon=True).start()
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); g=b.new_page(viewport={'width':1200,'height':900}); er=[]; g.on('pageerror',lambda e: er.append(str(e))); g.goto('http://127.0.0.1:5987/'); g.wait_for_timeout(1500)
    g.evaluate('k=>mxHist(k)',K['b']); g.wait_for_selector('#mxSug',timeout=8000); g.screenshot(path='/tmp/sug1.png'); g.click('#mxSug'); g.wait_for_timeout(700); T('the relay does not answer: said, and it can be pressed again',g.locator('#mxSug').is_enabled() and 'did not go through' in g.locator('#mxmsg').inner_text())
    ans[0]={'ok':True}; g.click('#mxSug'); g.wait_for_timeout(700); T('suggested: thanks, no second button',g.locator('#mxSug').count()==0 and 'thank you' in g.locator('#mxHistBody').inner_text()); T('the right product was sent',sent[-1][0]=='/v1/suggest' and sent[-1][1]['a']=='B000000001' and 'Zed' in sent[-1][1]['name'],sent[-1])
    g.evaluate('mxHistClose()'); g.evaluate('k=>mxHist(k)',K['b']); g.wait_for_timeout(1200); T('remembered',g.locator('#mxSug').count()==0 and 'thank you' in g.locator('#mxHistBody').inner_text())
    g.evaluate('k=>mxHist(k)',K['a']); g.wait_for_timeout(1200); T('a listed product shows nothing of it','Restalker list' not in g.locator('#mxHistBody').inner_text()); T('no page errors',er==[],er); b.close()
r=c.post('/api/matrix/suggest',json={'key':K['b']},headers=H).get_json(); T('a second try is refused politely',not r['ok']); r=c.post('/api/matrix/suggest',json={'key':'junk'},headers=H).get_json(); T('an unknown product does no harm',not r['ok'],r['msg'][:40])
print(ok,'pass',bad,'fail'); os._exit(bad>0)
