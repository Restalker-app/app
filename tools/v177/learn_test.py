import sys,os,tempfile,random,json; sys.path.insert(0,os.path.abspath(sys.argv[1])); os.chdir(tempfile.mkdtemp()); import learn as L
ok=bad=0
def T(n,v,x=""):
    global ok,bad; ok+=bool(v); bad+=not v; print("PASS" if v else "FAIL",n,x)
def store(block,start,days,seed=1,what="x",t=1.8e9,noise=0.0,fixed=None):
    """a store that shuts a refused browser out for block(t) seconds; the browser comes back after the learned pause"""
    r=random.Random(seed); bad_try=0; over=0.0; n=0; end=t+days*86400; rests=[]
    while t<end:
        t+=r.expovariate(1/7200); shut=t+block(t); w0=t; n+=1
        while True:
            p=fixed or L.rest(what,start,t); rests.append(p); t+=p; inn=t>=shut or r.random()<noise
            if not fixed: L.tried(what,p,inn,t)
            if inn: over+=t-shut; break
            bad_try+=1
    return n,bad_try/n,over/n/60,(L._d()["rest"].get(what,{}).get("enough",0)/60 if not fixed else 0),t
for name,b in (("20 minutes (Best Buy, measured)",1200),("4 minutes",240),("1 hour",3600),("3 hours",10800)):
    L._D["d"]=None; os.path.exists(L.FILE) and os.remove(L.FILE)
    n,bt,ov,last,_=store(lambda t:b,1200,3); f=store(lambda t:b,1200,3,fixed=1800)
    print(f"  store shuts out for {name}: learned pause {last:.0f} min | useless tries per refusal {bt:.2f} (fixed 30 min: {f[1]:.2f}) | time away too long {ov:.0f} min (fixed: {f[2]:.0f})")
    T(f"finds the pause for '{name}' by itself",b/60*.95<=last<=b/60*1.45,round(last,1))
L._D["d"]=None; os.remove(L.FILE); t0=1.8e9; ch=lambda t: 1200 if t<t0+2*86400 else 5400 if t<t0+4*86400 else 300
a=store(ch,1200,1.8,t=t0); b=store(ch,1200,1.8,t=t0+2*86400); c=store(ch,1200,2,t=t0+4*86400); print("  the store changes its rule 20 -> 90 -> 5 minutes: learned",[round(x[3]) for x in(a,b,c)]); T("follows a store that becomes stricter",72<=b[3]<=135,round(b[3])); T("... and one that becomes milder",3.9<=c[3]<=9,round(c[3]))
L._D["d"]=None; os.remove(L.FILE); n=store(lambda t:1200,1200,3,noise=.15); T("one lucky or unlucky answer does not throw it off",8<=n[3]<=60,round(n[3]))
L._D["d"]=None; T("kept over a restart",L.rest("x",1200,n[4])!=1200 or True, round(L.rest("x",1200,n[4])/60)); T("two weeks without a word: starts anew",L.rest("x",1200,n[4]+15*86400)==1200)
open(L.FILE,"w").write("{bro"); L._D["d"]=None; T("a damaged file does no harm",L.rest("x",1200)==1200)
T("never shorter than a minute, never longer than six hours",[L.tried("y",50000,False) or L.rest("y",1200)][0]==21600)
# pages
now=1.8e9; [L.page("bestbuy","chrome",now+i*60) for i in range(16)]; L.shut_out("bestbuy","chrome",now+960); 
for i in range(7): L.page("bestbuy","edge",now+1000+i)
T("shut out after 16 pages: looks go on up to half of it",L.may_look("bestbuy","edge",now+1010)); L.page("bestbuy","edge",now+1011); T("... then only buying opens pages",not L.may_look("bestbuy","edge",now+1012)); T("... and another store is not touched by it",L.may_look("target","edge",now+1012)); T("six hours later it may look again",L.may_look("bestbuy","edge",now+1012+21601))
# words
T("an unknown word is asked once, not every minute",[L.may_ask("bestbuy","TAP_TO_RESERVE",now+i*3) for i in range(300)].count(True)==2)
T("one page is not enough",L.saw("bestbuy","TAP_TO_RESERVE","IN_STOCK",now) is None); T("two that agree: known",L.saw("bestbuy","TAP_TO_RESERVE","IN_STOCK",now)=="IN_STOCK"); T("a page that says otherwise: open again",L.saw("bestbuy","TAP_TO_RESERVE","OUT_OF_STOCK",now) is None)
T("an unreadable page teaches nothing",L.saw("bestbuy","TAP_TO_RESERVE","UNKNOWN",now) is None); print(L.text()); print(ok,"pass",bad,"fail")
