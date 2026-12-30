import sys,os,tempfile; sys.path.insert(0,sys.argv[1]); os.chdir(tempfile.mkdtemp())
import push_listener as pl,home,requests
S=open('/home/claude/work/service/hotstock_settings.txt').read(); ok=bad=0
def T(n,v,x=''):
    global ok,bad; ok+=bool(v); bad+=not v; print('PASS' if v else 'FAIL',n,x)
R=[]
class Ctx:
    def route(s,rx,f): R.append((rx,f))
class Rt:
    def __init__(s,u): s.request=type('r',(),dict(url=u))(); s.got=None
    def fulfill(s,**k): s.got=k
    def continue_(s): s.got='let through'
m=pl.manager(); m._serve_alert_service(Ctx()); U='https://onesignal.com/api/v1/sync/1d374175-8b81-4731-8c3e-c3908fd1532a/web?callback=__jp7'; W='https://cdn.onesignal.com/sdks/OneSignalSDKWorker.js?appId=x'
go=lambda u: next((f(r),r.got)[1] for rx,f in R for r in [Rt(u)] if rx.match(u))
class A:
    def __init__(s,c,t): s.status_code,s.text,s.content=c,t,t.encode()
requests.get=lambda *a,**k: A(204,'')
home.fetch=lambda p,ok=None,**k: (_ for _ in ()).throw(ValueError('no'))
T('nothing reachable at all: the page asks for itself, no crash',go(U)=='let through',m._served)
asked=[]; home.fetch=lambda p,ok=None,**k: (asked.append(p),S if 'sync' in p else 'importScripts("x");'+' '*60)[1]
g=go(U); T('own question filtered, no kept copy: the copy at home, under the name the page asked for',g!='let through' and '__jp7({' in g['body'] and '__jp0(' not in g['body'],asked)
T('the helper file too',go(W)!='let through' and asked[-1]=='pc/service/onesignal_worker.txt',m._served)
requests.get=lambda u,**k: A(200,S.replace('true','true ',1) if 'sync' in u else 'w'*99); g=go(U); T('asked by the program: that one is used',m._served['settings']=='asked by the program')
requests.get=lambda *a,**k: (_ for _ in ()).throw(OSError('cut')); home.fetch=lambda *a,**k: 1/0; g=go(U); T('later filtered: the last good copy, home not needed',g!='let through' and 'last good copy' in m._served['settings'])
print(ok,'pass',bad,'fail')
