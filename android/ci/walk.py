"""the PACKED store app on a virtual phone, internet off: the version of today gets products and switches, the new one is put over it -
everything must still be there; then every screen is opened. usage: walk.py old.apk new.apk"""
import subprocess as sp,re,sys,time,base64,html
PK='com.restalker.mobile'
def sh(c,t=60):
    try: return sp.run('adb '+c,shell=True,capture_output=True,text=True,timeout=t).stdout
    except Exception as e: return 'ERR '+str(e)[:80]
def nodes():
    for _ in range(4):
        sh('shell uiautomator dump /sdcard/u.xml'); x=sh('shell cat /sdcard/u.xml')
        if '<node' in x: break
        time.sleep(2)
    out=[]
    for m in re.finditer(r'<node [^>]*?text="([^"]*)"[^>]*?content-desc="([^"]*)"[^>]*?bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"',x):
        t=html.unescape(m[1] or m[2]).strip()
        if t: a=list(map(int,m.groups()[2:])); out.append((t,(a[0]+a[2])//2,(a[1]+a[3])//2,a[1],a[3]))
    return out
def texts(): return [n[0] for n in nodes()]
def tap(rx,wait=2.0,last=False):
    n=[x for x in nodes() if re.search(rx,x[0])]
    if not n: return False
    x=n[-1] if last else n[0]; sh(f'shell input tap {x[1]} {x[2]}'); time.sleep(wait); return True
bad=[]
def say(n,ok,more=''):
    print(('PASS ' if ok else 'FAIL ')+n+('  | '+str(more)[:600] if more else ''),flush=True)
    if not ok: bad.append(n)
def pic(name):
    sh(f'shell screencap -p /sdcard/{name}.png'); sh(f'pull /sdcard/{name}.png {name}.png')
    sp.run(f"python3 -c \"from PIL import Image;i=Image.open('{name}.png').convert('RGB');i.thumbnail((300,640));i.save('{name}.jpg',quality=60)\"",shell=True)
    try: print('PIC',name,base64.b64encode(open(name+'.jpg','rb').read()).decode(),flush=True)
    except Exception as e: print('no picture',e)
def start(): sh(f'shell monkey -p {PK} -c android.intent.category.LAUNCHER 1'); time.sleep(9)
def crashed(): 
    l=sh('logcat -d -b crash -t 200'); return PK in l and l[-900:]
def clear():       # first-start questions
    for _ in range(5):
        if not tap(r'^(Not now|Skip|Got it|OK|Later|Close|Continue|Done|Don.t allow|No thanks)$',1.5): break
def saved():
    """the products as the app itself has them saved on the phone (the test phone allows looking into its files)"""
    import json
    sh('root',20); time.sleep(4); sh('wait-for-device',60); time.sleep(1); out={}; names=sh(f'shell ls /data/data/{PK}/files/rk').split()
    for f in names:
        if not f.endswith('.json'): continue
        try: j=json.loads(sh(f'shell cat /data/data/{PK}/files/rk/{f}',30))
        except Exception: continue
        def walk(o):
            if isinstance(o,dict):
                if o.get('asin') and ('cap' in o or 'buy' in o): out[f+':'+str(o['asin'])]={k:o.get(k) for k in ('name','cap','buy','watch','kind','set','year','qty')}
                for v in o.values(): walk(v)
            elif isinstance(o,list):
                for v in o: walk(v)
        walk(j)
    return names,out
def listing0():
    """every product line and switch text on the Watch screen, from top to bottom"""
    tap(r'^Watch$',1.5,last=True); tap(r'^Hide the steps$',1.5); out=[]
    for _ in range(14):
        t=[x for x in texts() if re.search(r'Box|Bundle|Pack|Booster|cap \$|\d+ products?|Alerts only|Off \(|Buy',x) and not re.search('last seen|ago',x)]
        new=[x for x in t if x not in out]; out+=new; sh('shell input swipe 540 1700 540 800 500'); time.sleep(.8)
        if not new and _>3: break
    for _ in range(16): sh('shell input swipe 540 700 540 1900 120')
    time.sleep(1); return sorted(out)
old,new=sys.argv[1:3]
sh('shell cmd connectivity airplane-mode enable'); sh('shell svc wifi disable'); sh('shell svc data disable'); time.sleep(5)
for _ in range(6):
    if not tap(r'^(Wait|Close app)$',8): break
print(sh(f'install -r -g {old}',200)); sh('logcat -c'); start(); print('first screen:',texts()[:40]); clear(); print('then:',texts()[:60])
link='https://www.amazon.com/dp/B0GXC89N66'
sh(f"shell am start -n {PK}/.ui.MainActivity -a android.intent.action.SEND -t text/plain --es android.intent.extra.TEXT '{link}'"); time.sleep(4); t=texts(); print('shared link:',t[:40])
tap(r'^Add product$',3,last=True); clear()
for a in ('B0F1TESTAA','B0F2TESTBB','B0F3TESTCC'):
    sh(f"shell am start -n {PK}/.ui.MainActivity -a android.intent.action.SEND -t text/plain --es android.intent.extra.TEXT 'https://www.amazon.com/dp/{a}'"); time.sleep(4)
    if a=='B0F2TESTBB': tap(r"^Most you.ll pay",1); sh('shell input text 123'); sh('shell input keyevent 4'); time.sleep(1); tap(r'^Buy it when in stock$',1)
    tap(r'^Add product$',3,last=True); clear()
tap(r'^Settings$',2,last=True); s0=texts(); print('settings old:',s0[:60]); tap(r'^Products$',2); print('products box:',texts()[:60]); tap(r'^Add all MTG products$',4); print('after add all:',texts()[:30]); tap(r'^Add( \d+)?$|^Add \d+',4,last=True); clear()
tap(r'^Watch$',2,last=True); tap(r'^Watch all$',3); clear(); f0,w0=saved(); print('old, saved products:',len(w0),'files',f0,list(w0.items())[:2]); pic('old_watch')
time.sleep(3); sh('shell am force-stop '+PK); time.sleep(2); print(sh(f'install -r -g {new}',200)); sh('logcat -c'); start(); clear(); f1,w1=saved()
say('the new version starts over the old one',PK in sh('shell dumpsys activity activities | grep -m1 ResumedActivity') and not crashed(),crashed() or '')
say('your products and switches are still there',len(w0)>2 and all(w1.get(k)==v for k,v in w0.items()),(len(w0),len(w1),[(k,v,w1.get(k)) for k,v in w0.items() if w1.get(k)!=v][:3],'files gone:',[x for x in f0 if x not in f1])); pic('new_watch')
v=sh(f'shell dumpsys package {PK} | grep versionName'); print(v.strip())
seen={}
for tab in ('Bought','Activity','Settings','Watch'):
    ok=tap('^'+tab+'$',2.5,last=True); seen[tab]=texts(); say('screen '+tab+' opens',ok and len(seen[tab])>4 and not crashed(),seen[tab][:12]); pic('new_'+tab.lower())
tap('^Settings$',2,last=True)
for sec in ('Linked devices','Other stores','Notifications','Products','Trackers','Community','Watching','Buying','Your data','Help and about'):
    n=len(texts()); hit=tap('^'+sec+'$',2.0)
    if not hit: sh('shell input swipe 540 1700 540 700 400'); time.sleep(1.2); hit=tap('^'+sec+'$',2.0)
    if hit: say('Settings, '+sec,not crashed(),len(texts())); 
    if hit and sec=='Other stores':
        pic('new_stores')
        if tap(r'^Sign in',5): say("a store's sign-in page opens",not crashed(),texts()[:8]); pic('new_signin'); tap('^Done$',2)
    if hit: tap('^'+sec+'$',1.0)
tap('^Watch$',2,last=True)
nd=[x for x in nodes() if re.search('Collector|Bundle|Booster',x[0])]
if nd: sh(f'shell input tap {nd[0][1]} {nd[0][2]}'); time.sleep(3); say("a product's own page opens",not crashed(),texts()[:20]); pic('new_product'); sh('shell input keyevent 4'); time.sleep(1.5)
if tap(r'^\+? ?Add$',3): say('the add sheet opens',not crashed(),texts()[:14]); pic('new_add'); sh('shell input text amazon.com/dp/B0F1234567'); time.sleep(2); pic('new_add_keys'); sh('shell input keyevent 4'); time.sleep(1); sh('shell input keyevent 4'); time.sleep(1.5)
start(); sv=sh(f'shell dumpsys activity services {PK} | grep -c ServiceRecord').strip(); print('watching service records:',sv)
sh('shell am force-stop '+PK); start(); clear(); f2,w2=saved(); say('still there after a restart',bool(w2) and w2==w1,(len(w1),len(w2)))
sh(f'shell monkey -p {PK} --pct-syskeys 0 --pct-appswitch 5 --throttle 100 -s 777 2500 > /dev/null',600); say('2500 random taps: no crash',not crashed(),crashed() or '')
print('RESULT',len(bad),'failed',bad)
