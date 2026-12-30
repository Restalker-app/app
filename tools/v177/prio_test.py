import sys; sys.path.insert(0,sys.argv[1]); import cpu_monitor as c
class P:
    def __init__(s,pid,pp,cl,n=0,err=False): s.pid,s._pp,s._cl,s._n,s.err=pid,pp,cl,n,err; P.N=getattr(P,'N',0)+1; s.ct=P.N
    def ppid(s): return s._pp
    def create_time(s): return s.ct
    def cmdline(s):
        if s.err: raise RuntimeError("gone")
        return s._cl
    def nice(s,v=None):
        if v is None: return s._n
        s._n=v
K=[P(1,0,["chrome","--rk-store=buy-chrome"]),P(2,1,["chrome","--type=renderer"]),P(3,2,["crash"]),P(4,0,["chrome","--rk-store=target"]),P(5,4,["r"]),P(6,0,["node"]),P(7,6,["firefox.exe","-profile",r"C:\\R\\buyer_profile_firefox"]),P(8,7,["firefox.exe","-contentproc"]),P(9,0,["chrome","--rk-store=buyer"]),P(10,0,["x"],err=True),P(11,0,["chrome","--rk-store=alerts"]),P(12,0,["chrome","--rk-store=reader"])]
class PS: 
    @staticmethod
    def cpu_count(): return 32
me=P(99,0,[]); ok=bad=0
def T(n,v,x=""):
    global ok,bad; ok+=bool(v); bad+=not v; print("PASS" if v else "FAIL",n,x)
c.apply_priorities(PS,me,False,kids=K,cores=32); g=lambda: {k.pid:k._n for k in K}
T("the buying browsers and all they started: normal; readers, alerts, helpers: lowest",{p for p,v in g().items() if v==0}=={1,2,3,7,8,9},g())
c.apply_priorities(PS,me,True,kids=K,cores=32); T("while a game runs: everything lowest, as before",all(v==10 for v in g().values()),g())
c.apply_priorities(PS,me,False,kids=K,cores=32); T("the game over: the buying browsers are back at normal",g()[1]==0 and g()[8]==0 and g()[4]==10)
K.append(P(30,99,[r"C:\x\node.exe",r"C:\x\cli.js","run-driver"])); c.apply_priorities(PS,me,False,kids=K,cores=32); T("the helper that carries the commands: normal, like the program",g()[30]==0,g()[30]); c.apply_priorities(PS,me,True,kids=K,cores=32); T("while a game runs it is as low as the rest",g()[30]==10); c.apply_priorities(PS,me,False,kids=K,cores=32)
K.append(P(31,99,[r"C:\x\pythonw.exe",r"C:\R\keeper.py","--keep"])); c.apply_priorities(PS,me,False,kids=K,cores=32); a=g()[31]; c.apply_priorities(PS,me,True,kids=K,cores=32); T("the helper behind Start again / Close is never put behind the browsers, also while a game runs",a==0 and g()[31]==0 and g()[30]==10,(a,g()[31]))
K[1:1]=[P(20,1,["new renderer"])]; c.apply_priorities(PS,me,False,kids=K,cores=32); T("a page process started later",g()[20]==0)
K[:]=[P(1,0,["chrome","--rk-store=target"])]; c.apply_priorities(PS,me,False,kids=K,cores=32); T("a process number used again by another browser is NOT taken for the old one",g()[1]==10,g())
print(ok,"pass",bad,"fail")
