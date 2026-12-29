"""folding, turning and small windows + memory, on a virtual phone with the packed store app. usage: fold.py old.apk new.apk"""
import subprocess as sp,re,sys,time,base64,html,socket
sys.argv=[sys.argv[0]]+sys.argv[1:]
src=open(__file__.replace('fold.py','walk.py')).read().split("old,new=sys.argv[1:3]")[0]; exec(src)
old,new=sys.argv[1:3]
RELAY='restalker-relay.restalker.workers.dev'
def relaunches(): return len(re.findall(r'wm_(?:relaunch|destroy)[^\n]*restalker[^\n]*',sh('logcat -d -b events'))) 
def size(w=None,h=None,d=None):
    if w: sh(f'shell wm size {w}x{h}'); sh(f'shell wm density {d}')
    else: sh('shell wm size reset'); sh('shell wm density reset')
    time.sleep(4)
def turn(r): sh('shell settings put system accelerometer_rotation 0'); sh(f'shell settings put system user_rotation {r}'); time.sleep(4)
def frame():
    x=sh('shell dumpsys window windows'); m=re.search(r'Window\{[^\n]*'+PK+r'[^\n]*\n(?:.*\n){0,60}?.*?(?:frame|mFrame)=\[(\d+),(\d+)\]\[(\d+),(\d+)\]',x); lb=re.search(r'letterbox[^\n]{0,80}(true|mode=\w+)',sh('shell dumpsys activity activities'),re.I)
    disp=sh('shell wm size').strip().split()[-1]; return (list(map(int,m.groups())) if m else None),disp,(lb.group(0) if lb else '')
def share(a): sh(f"shell am start -n {PK}/.ui.MainActivity -a android.intent.action.SEND -t text/plain --es android.intent.extra.TEXT 'https://www.amazon.com/dp/{a}'"); time.sleep(4)
sh('shell cmd connectivity airplane-mode enable'); time.sleep(4)
for _ in range(6):
    if not tap(r'^(Wait|Close app)$',8): break
for name,apk in (('OLD',old),('NEW',new)):
    sh('uninstall '+PK); size(); turn(0); print(name,sh(f'install -r -g {apk}',200).strip()); start(); clear()
    for a in ('B0F1TESTAA','B0F2TESTBB','B0F3TESTCC'): share(a); tap(r'^Add product$',3,last=True); clear()
    # 1 typed text in an open window
    share('B0F4TESTDD'); t0=texts(); n=[x for x in nodes() if re.search(r"^Most you.ll pay",x[0])]; 
    if n: sh(f'shell input tap {n[0][1]} {n[0][2]}'); time.sleep(1); sh('shell input text 137'); time.sleep(1)
    before=[x for x in texts() if '137' in x]; print(name,'window before:',t0[:14],'typed',before)
    sh('logcat -b events -c'); res=[]
    for what,f in (('unfolded',lambda:size(2208,1840,420)),('folded again',lambda:size()),('turned',lambda:turn(1)),('turned back',lambda:turn(0)),('half the screen',lambda:size(1080,1200,420)),('whole screen',lambda:size())):
        f(); t=texts(); res.append((what,any('137' in x for x in t))); 
        if what in('unfolded','turned','half the screen'): pic(name.lower()+'_'+what.replace(' ','_'))
    (say if name=='NEW' else lambda n,ok,m='':print('INFO',ok,n,'|',m))(name+' what is typed stays through folding, turning and a small window',bool(before) and all(x[1] for x in res),(before,res,'rebuilt',relaunches()))
    sh('shell input keyevent 4'); time.sleep(1); sh('shell input keyevent 4'); time.sleep(1)
    start(); clear()
    # 2 the open place and the scroll position
    tap('^Settings$',2,last=True); tap('^Other stores$',2); sh('shell input swipe 540 1700 540 900 500'); time.sleep(1); a=texts()[:12]; sh('logcat -b events -c'); r=[]
    for f,g in ((lambda:size(2208,1840,420),size),(lambda:turn(1),lambda:turn(0))): f(); r.append(texts()[:12]); g(); r.append(texts()[:12])
    same=len([x for x in a if x in r[-1]])/max(1,len(a))
    (say if name=='NEW' else lambda n,ok,m='':print('INFO',ok,n,'|',m))(name+' the same place is still open and scrolled there',same>.7 and relaunches()==0,(round(same,2),'rebuilt',relaunches(),a,r[-1]))
    # 3 the store sign-in page is not reloaded
    tap(r'^Sign in',5); sh('logcat -b events -c'); size(2208,1840,420); size(); turn(1); turn(0)
    (say if name=='NEW' else lambda n,ok,m='':print('INFO',ok,n,'|',m))(name+' a store sign-in page is not rebuilt when folding or turning',relaunches()==0 and any('Done' in x or 'DONE' in x for x in texts()),('rebuilt',relaunches(),texts()[:5])); tap('^(Done|DONE)$',2)
    # 4 whole display, every screen
    if name=='NEW':
        for w,h,d,nm in ((2208,2208,420,'square'),(2208,1656,420,'wide43'),(1080,1728,420,'cover1016'),(1080,1200,420,'small'),(720,1100,320,'tiny')):
            size(w,h,d); start(); fr=frame(); okk=[]
            for tab in ('Bought','Activity','Settings','Watch'): okk.append(tap('^'+tab+'$',2,last=True) and len(texts())>3)
            say(f'screen {nm} {w}x{h}: fills the display, all four screens open',all(okk) and not crashed() and (not fr[0] or (fr[0][2]-fr[0][0],fr[0][3]-fr[0][1])==(w,h)),(okk,fr)); pic('fold_'+nm)
        size()
# 5 memory: with internet, but never talking to Restalker's own relay or the shared channel (a test phone must not count as a user)
def ps(): return [l.split() for l in sh('shell ps -A -o PID,NAME').splitlines() if PK in l or 'webview' in l.lower() or 'sandboxed' in l.lower()]
def mem(tag):
    tot=0; rows=[]
    for p,n in [(x[0],x[-1]) for x in ps()]:
        s=sh(f'shell cat /proc/{p}/status'); a=sum(int(m) for m in re.findall(r'(?:RssAnon|VmSwap):\s+(\d+)',s))//1024; rows.append((n.split(':')[-1][:40] if PK in n else n[:50],a)); tot+=a
    g=sh(f'shell dumpsys meminfo {PK}'); bm=re.findall(r'(?:Bitmap|Graphics:|Native Heap:|Java Heap:)[^\n]*',g)[:6]
    print('MEMORY',tag,'| all parts together',tot,'MB |',rows,'|',bm,flush=True); return tot
sh('root',20); time.sleep(5); sh('wait-for-device',60)
for host in (RELAY,'ntfy.sh','raw.githubusercontent.com','api.github.com'):
    for fam,cmd in ((socket.AF_INET,'iptables'),(socket.AF_INET6,'ip6tables')):
        try:
            for ip in {i[4][0] for i in socket.getaddrinfo(host,443,fam)}: sh(f'shell {cmd} -I OUTPUT -d {ip} -j REJECT')
        except Exception: pass
        sh(f'shell {cmd} -I OUTPUT -m string --algo bm --string {host} -j DROP')
print('blocked:',sh('shell iptables -L OUTPUT -n | head -14'))
sh('shell cmd connectivity airplane-mode disable'); time.sleep(15); print('relay reachable from the phone (must be nothing):',repr(sh(f'shell "echo | timeout 6 nc -w 5 {RELAY} 443 && echo OPEN"')),'| amazon:',repr(sh('shell "timeout 8 nc -w 5 www.amazon.com 443 < /dev/null && echo OPEN"')))
start(); clear(); m=[mem('app open, Watch')]
share('B0GXC89N66'); tap(r'^Add product$',3,last=True); clear()
tap('^Settings$',2,last=True); tap('^Other stores$',2); 
if tap(r'^Sign in',12): m.append(mem('a store page open')); pic('mem_store'); tap('^(Done|DONE)$',2)
tap('^Watch$',2,last=True); tap(r'^(Start watching|Watch all)$',5); clear(); tap(r'^Start watching$',5); clear(); time.sleep(60); m.append(mem('watching, app open')); print(texts()[:14])
sh('shell input keyevent 3'); b=[]
for i in range(4): time.sleep(45); b.append(mem(f'watching in the background {i+1}'))
say('memory stays far under the smallest limit that Google sets (1000 MB in the background, 2000 MB open)',max(b)<700 and max(m)<1400,(m,b))
print('RESULT',len(bad),'failed',bad)
