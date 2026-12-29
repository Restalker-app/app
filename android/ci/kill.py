"""Android closes the app while it watches in the background (no battery permission): does it crash when Android starts the service again? usage: kill.py old.apk new.apk"""
import sys,re,time
src=open(__file__.replace('kill.py','walk.py')).read().split("old,new=sys.argv[1:3]")[0]; exec(src)
old,new=sys.argv[1:3]
sh('shell cmd connectivity airplane-mode enable'); time.sleep(4); sh('root',20); time.sleep(5); sh('wait-for-device',60)
for _ in range(6):
    if not tap(r'^(Wait|Close app)$',8): break
for name,apk in (('OLD',old),('NEW',new)):
    sh('uninstall '+PK); print(name,sh(f'install -r -g {apk}',200).strip()); start(); clear()
    sh(f"shell am start -n {PK}/.ui.MainActivity -a android.intent.action.SEND -t text/plain --es android.intent.extra.TEXT 'https://www.amazon.com/dp/B0F1TESTAA'"); time.sleep(4); tap(r'^Add product$',3,last=True); clear()
    tap('^Watch$',2,last=True); tap(r'^Start watching$',5); clear(); print('watching:',[x for x in texts() if 'atching' in x][:3]); sh('shell input keyevent 3'); time.sleep(20)
    sh('logcat -c'); sh('logcat -b crash -c'); hits=0; again=0
    for i in range(6):
        pid=sh(f'shell pidof {PK}').strip()
        if not pid:
            sh(f'shell monkey -p {PK} -c android.intent.category.LAUNCHER 1'); time.sleep(8); tap(r'^Start watching$',4); sh('shell input keyevent 3'); time.sleep(20); pid=sh(f'shell pidof {PK}').strip()
        sh(f'shell kill -9 {pid.split()[0] if pid else 0}'); time.sleep(12+i*14)
        l=sh('logcat -d -b crash'); n=len(re.findall(r'ForegroundServiceStartNotAllowed.{0,40}',l)); c=len(re.findall('FATAL EXCEPTION',l)); hits=c; again+=bool(sh(f'shell pidof {PK}').strip())
        print(name,'round',i+1,'closed; running again:',bool(sh(f'shell pidof {PK}').strip()),'crashes so far',c,'refused words',n,flush=True)
    note=re.findall(r'(Restalker stopped watching|Restalker is running|Watching)',sh('shell dumpsys notification --noredact')); refs=len(re.findall('not allowed',sh('logcat -d | grep -i startForeground')))
    print(name,'RESULT crashes',hits,'came back',again,'of 6; notices',sorted(set(note)),'refusals in the log',refs,flush=True); print(sh('logcat -d -b crash')[:1500] if hits else '')
