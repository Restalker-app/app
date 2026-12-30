import sys,os,tempfile,time,json,threading; P=sys.argv[1]; sys.path.insert(0,P); os.chdir(tempfile.mkdtemp())
import app,buddy,push_listener as pl,matrix,finder,yaml
ok=bad=0
def T(n,v):
    global ok,bad; ok+=bool(v); bad+=not v; print('PASS' if v else 'FAIL',n,flush=True)
T('all program files say the same version',app.old_files()==[]); 
app.ensure_push_trackers(); tr=yaml.safe_load(open('trackers.yaml'))['trackers']; T('Restock Buddy is a tracker, switched on',any(t['id']=='restockbuddy' and t['active'] for t in tr))
app.ensure_push_trackers(); T('listed once',sum(t['id']=='restockbuddy' for t in yaml.safe_load(open('trackers.yaml'))['trackers'])==1)
c=app.app.test_client(); H={'Host':'127.0.0.1:5000'}; h=c.get('/trackers',headers=H).get_data(as_text=True); T('it has its row and its link on the Trackers page','Restock Buddy' in h and 'bsky.app/profile/restockbuddy.app' in h and 'public posts, live' in h)
rows=[dict(id='bb',url='https://www.bestbuy.com/product/x/JJ8VP754T6',match_name='Nauctis Secret Lair Bundle',kind='bundle',max_price=95,active=True),dict(id='am',url='https://www.amazon.com/dp/B0HNTNV94J',match_name='Nauctis Collector Booster Box',kind='box',max_price=350,active=True)]
cfg=app.load(app.TARGETS_PATH,'targets'); cfg['targets']=rows; app.save(app.TARGETS_PATH,cfg)
for m,f in ((app.ground_truth_poller,'run'),(app.tracker_feed_poller,'run'),(app.tcg_index,'run')): setattr(m,f,lambda *a,**k: None)
app.discord_source.run=lambda *a,**k:None
cfg=app.load(app.TRACKERS_PATH,'trackers',extra_keys=['excluded'])
for t in cfg['trackers']:
    if t.get('kind')=='push': t['active']=False
app.save(app.TRACKERS_PATH,cfg)
feed=[]; iso=lambda t: time.strftime('%Y-%m-%dT%H:%M:%S',time.gmtime(t))+'.000Z'
buddy.Live.run_live=lambda self: None; buddy.latest=lambda n=5,timeout=10: [(i,x,iso(t)) for i,x,t in feed]
S=[]; finder.start_search=lambda key,spec,stores,add,**k: (S.append((key,tuple(stores))),True)[1]; app._search_tcg=lambda k: None
r=c.post('/api/start',json={},headers=H).get_json(); T('starts with no tracker that needs a sign-in',r.get('ok')); print(r)
feed.insert(0,('a1','Magic: The Gathering Nauctis: The Sunken Realm Secret Lair Bundle\nPre-order open at Best Buy, $94.99 (list price)',time.time()+1)); time.sleep(7)
al=open(app.ALERTS_OUT).read(); T('a post becomes an alert of that product within seconds','restockbuddy' in al and ',bb,' in al)
feed.insert(0,('a2','Magic: The Gathering Nauctis, the Sunken Realm Collector Booster Display\nBack in stock at Best Buy, $349.99 (list price)',time.time())); time.sleep(7)
T('a product without a link at that store: its page is looked for',len(S)==1 and S[0][1]==('bestbuy',)); print(S)
feed.insert(0,('a3','Magic: The Gathering Nauctis, the Sunken Realm Collector Booster Display\nBack in stock at Best Buy, $349.99 (list price)',time.time())); time.sleep(7); T('not searched again and again',len(S)==1)
app._want_asked.clear(); K=matrix.key_of(rows[1]); app._cleared(K,'bestbuy',True); pl.WANT_LINK(rows[1],'bestbuy'); time.sleep(.5); T('a link you removed is not looked for by an alert (links_cleared)',len(S)==1)
pl.WANT_LINK(rows[1],'target'); time.sleep(.5); T('... another store still is',len(S)==2); app._cleared(K,None,False); app._want_asked.clear(); pl.WANT_LINK(rows[1],'bestbuy'); time.sleep(.5); T('... and again after your own Refresh links',len(S)==3)
r=c.post('/api/matrix/clearlink',json={'id':'bb'},headers=H).get_json(); T('removing a link in the table notes it',r['ok'] and (matrix.key_of(rows[0]),'bestbuy') in app._cleared())
r=c.post('/api/matrix/link',json={'key':matrix.key_of(rows[1]),'store':'target','url':'https://www.target.com/p/x/-/A-95252525'},headers=H).get_json(); T('a link typed again is forgotten there',r['ok'] and (K,'target') not in app._cleared())
st=json.dumps(app.STATUS.get('trackers',{}).get('restockbuddy',{})); T('its state is shown (reached)','"ok": true' in st.lower()); print(st)
app.STATE['stop_event'].set(); time.sleep(6.5); n=len(open(app.ALERTS_OUT).read()); feed.insert(0,('a4','Magic: The Gathering Nauctis: The Sunken Realm Secret Lair Bundle\nBack in stock at Best Buy, $93.99 (list price)',time.time())); time.sleep(7); T('after Stop nothing more is read',len(open(app.ALERTS_OUT).read())==n)
print(ok,'pass',bad,'fail'); os._exit(bad>0)
