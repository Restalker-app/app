import sys,time,threading,http.server,json,os,tempfile; sys.path.insert(0,sys.argv[1]); os.chdir(tempfile.mkdtemp())
import push_listener as pl, buddy, hotness, matrix, products
ok=0; bad=0
def T(n,v,x=''):
    global ok,bad; ok+=bool(v); bad+=not v; print('PASS' if v else 'FAIL',n,x)
U={'bestbuy':'https://www.bestbuy.com/product/x','amazon':'https://www.amazon.com/dp/B0HNTNV94J','walmart':'https://www.walmart.com/ip/1'}
tg=lambda i,n,k,s,c: dict(id=i,match_name=n,kind=k,url=U[s],max_price=c,active=True)
tgs=[tg('bb_slb','Nauctis Secret Lair Bundle','bundle','bestbuy',95),tg('am_box','Nauctis Collector Booster Box','box','amazon',350),tg('am_deck','Nauctis Merfolk Regiment Precon Commander Deck','commander_deck','amazon',55),tg('wm_hob','The Hobbit Collector Booster Box','box','walmart',485)]
P=["Magic: The Gathering Nauctis: The Sunken Realm Secret Lair Bundle\nPre-order open at Best Buy, $94.99 (list price)",
   "Magic: The Gathering Nauctis, the Sunken Realm Collector Booster Display\nPre-order open at Best Buy, $349.99 (list price)",
   "Magic: The Gathering Star Trek Commander Deck: Klingon Fury\nBack in stock at Walmart (reseller), $48.97",
   "Magic: The Gathering Marvel Darkhold Destiny Collector Booster Box\nPre-order open at Best Buy, $459.99 (list price)"]
m=pl.manager(); marks=[]; hotness.mark=lambda i,why='': marks.append(i); want=[]; pl.WANT_LINK=lambda t,s: want.append((t['id'],s))
m.targets=tgs; m.recording=True; m.out_path='alerts.csv'; m.log_fn=lambda s:None
feed=lambda x: (lambda r: m.outside('restockbuddy',time.time(),r['text']) if r and r['open'] and not r['reseller'] else None)(buddy.read(x,'2026-12-29T10:44:18.000Z'))
T('the bundle he missed at 2:44 is heard and looked at at once',[t['id'] for t in feed(P[0]) or []]==['bb_slb'] and marks==['bb_slb'])
marks.clear(); r=feed(P[1]); T('a product without a link at that store: the link is looked for at once, nothing else',r==[] and want==[('am_box','bestbuy')] and not marks)
want.clear(); T("a reseller's price is not passed on",feed(P[2]) is None and not marks)
T('a product that is not watched does nothing',feed(P[3])==[] and not marks and not want)
r=feed(P[0].replace('94.99','120.00')); T('over his cap: no look',r==[] and not marks)
T('the same post again is not two alerts',(m.outside('restockbuddy',time.time(),buddy.read(P[0])['text']),marks==[])[1])
T('junk and empty posts do no harm',all(buddy.read(x) is None for x in ('','hello','a\nb',None)))
T('sold-out posts are not a restock',buddy.read("X\nSold out at Best Buy, $5")['open'] is False)
# the list way against a pretend network: old posts are not news, new ones arrive once, garbage and refusals do not stop it
now=[0]; feedrows=[]
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(s):
        now[0]+=1; b=b'{broken' if now[0]%4==2 else json.dumps(dict(feed=feedrows)).encode(); s.send_response(500 if now[0]%4==3 else 200); s.end_headers(); s.wfile.write(b)
    def log_message(s,*a): pass
h=http.server.ThreadingHTTPServer(('127.0.0.1',0),H); threading.Thread(target=h.serve_forever,daemon=True).start(); buddy.LIST=f'http://127.0.0.1:{h.server_port}/?limit='
iso=lambda t: time.strftime('%Y-%m-%dT%H:%M:%S',time.gmtime(t))+'.000Z'; row=lambda i,t,x: dict(post=dict(uri='at://d/p/'+i,record=dict(text=x,createdAt=iso(t))))
got=[]; L=buddy.Live(lambda i,t,c,how: got.append(i),every=.1); feedrows[:]=[row('old',time.time()-9000,P[0])]; threading.Thread(target=L.run_list,daemon=True).start(); time.sleep(.6)
T('what was posted before the start is not news',got==[]); feedrows.insert(0,row('new',time.time(),P[1])); time.sleep(1.2); T('a new post arrives once, through errors and broken answers',got==['new'])
buddy.CHECK=1e9; T('while the live line is up the list is hardly asked',(setattr(L,'up',time.time()+99),setattr(L,'tried',time.time()),time.sleep(.3),now.append(now[0]),time.sleep(.6),now[0]==now[1])[-1])
buddy.CHECK=.2; L.up=time.time()+99; n1=now[0]; time.sleep(1.3); T('... but once a minute as a check (here: every 0.2 s)',now[0]>=n1+2,(n1,now[0])); L.stop=True
# a line that is open but dead (it takes everything and never says anything): opened anew, from the place where it stopped - the post of that time is not lost
import wsclient; opened=[]; P2=iso(time.time())
class W:
    def __init__(s,u): opened.append(u); s.n=0
    def recv(s,timeout=20):
        s.n+=1
        if len(opened)==3 and s.n==1: return json.dumps(dict(did=buddy.DID,time_us=int(time.time()*1e6),commit=dict(operation='create',collection='app.bsky.feed.post',rkey='late',record=dict(text=P[1],createdAt=iso(time.time())))))
        time.sleep(.05); return None
    def ping(s): pass
    def close(s): pass
wsclient.WS=W; buddy.QUIET=.4; got.clear(); L2=buddy.Live(lambda i,t,c,how: got.append((i,how)),every=99); threading.Thread(target=L2.run_live,daemon=True).start(); time.sleep(6.5); L2.stop=True
T('a dead line is opened anew by itself and its post is not lost',len(opened)>=3 and ('late','live') in got,(len(opened),got)); T('each time from where it stopped, never further back than ten minutes','cursor=' not in opened[0] and all('cursor=' in u and time.time()*1e6-int(u.split('cursor=')[1])<700e6 for u in opened[1:]))
print(ok,'pass',bad,'fail')
