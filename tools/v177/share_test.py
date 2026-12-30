import sys,os,tempfile,random,json,statistics as S
P=os.path.abspath(sys.argv[1]); sys.path.insert(0,P); os.chdir(tempfile.mkdtemp()); import sweep,types,hotness
T0=1_800_000_000.0; clk=[T0]
class Tm(types.ModuleType): pass
tm=Tm("time"); import time as rt
for k in dir(rt): setattr(tm,k,getattr(rt,k))
tm.time=lambda:clk[0]; tm.sleep=lambda s:None; sweep.time=tm
names="hobbit hobbit_bundle aetherdrift commander_masters edge_of_eternities lorwyn nauctis_box nauctis_cbb nauctis_draft nauctis_merfolk nauctis_seal nauctis_slb nauctis_terrors neon_dynasty reality_bundle strixhaven star_trek".split()
age={"aetherdrift":.5,"commander_masters":.125,"edge_of_eternities":.5,"neon_dynasty":.125}
rows=[dict(id=n,url="https://www.amazon.com/dp/B0%08d"%i,max_price=100,name=n) for i,n in enumerate(names)]
hotness.age_share=lambda t,now=None:age.get(t["id"],1.0); hotness.is_hot=lambda *a:False
sweep._shopping=lambda t:True; sweep._engine_watches=lambda t:True; sweep.helpers_off=lambda s:False; sweep._unreadable=lambda st,i:False
sweep._HELPERS.clear(); sweep._HELPERS.update({("amazon",k):{"running":True} for k in("a","b","c","d","e")})
def run(alerts=(),secs=7200,gap=60/49.8):
    st=dict(store="amazon",poked={},each_n=0,running=True); sweep._S["amazon"]=st; sweep.AOD["last"].clear(); sweep.AOD["picked"].clear(); L={n:[] for n in names}; n=0; al=list(alerts); E=clk[0]+secs
    while clk[0]<E:
        clk[0]+=gap; st["each_n"]=0
        while al and al[0][0]<=clk[0]-E+secs: st.setdefault("tpoked",{})[al.pop(0)[1]]=clk[0]
        t=sweep._aod_due(st,rows,reserve=True)
        if t is None: continue
        sweep.AOD["picked"].pop(t["id"],None); sweep.AOD["last"][t["id"]]={"at":clk[0]}; L[t["id"]].append(clk[0]); n+=1
    return {k:[b-a for a,b in zip(v,v[1:])] for k,v in L.items()},n
ok=lambda n,c,d="":print("PASS" if c else "FAIL",n,d)
g,n0=run(); base={k:round(S.mean(v),1) for k,v in g.items()}; print("before: hobbit every",base["hobbit"],"s; others",min(v for k,v in base.items() if k!="hobbit"),"-",max(base.values()),"s; looks",n0)
if hasattr(sweep,"short_stay"):
    for i in range(3): sweep._short_note("hobbit",clk[0]-1-i,clk[0],False); clk[0]+=3600
    ok("three restocks gone on arrival: short stay",sweep.short_stay("hobbit"))
    g,n1=run(); new={k:round(S.mean(v),1) for k,v in g.items()}; mx={k:max(v) for k,v in g.items()}
    print("after: hobbit every",new["hobbit"],"s (longest",round(mx["hobbit"],1),"); others",min(v for k,v in new.items() if k!="hobbit"),"-",max(new.values()),"s (longest",round(max(mx.values())),"); looks",n1)
    ok("same number of looks",n1<=n0,f"{n0} {n1}"); ok("the Hobbit box is looked at every 4 s or sooner",new["hobbit"]<=4); young=[k for k in names if k not in age and k!="hobbit"]
    ok("every new product still within 60 s (they stay 5.5 minutes or more)",max(mx[k] for k in young)<60,str(round(max(mx[k] for k in young),1)))
    ok("two reports of one restock count once",(sweep._short_note("x",clk[0]-1,clk[0],False),clk.__setitem__(0,clk[0]+20),sweep._short_note("x",clk[0]-1,clk[0],True),sweep._short_load()["x"].__len__())[-1]==1)
    for i in range(6): sweep._short_note("deck",clk[0]-1,clk[0],True); clk[0]+=3600
    ok("a product that is still there when looked at: not short",not sweep.short_stay("deck"))
    clk[0]+=60; sweep._short_note("late",clk[0]-40,clk[0],False); ok("a look 40 s after the report says nothing","late" not in sweep._short_load())
    for nme in ("p1","p2","p3","p4"):
        for i in range(4): sweep._short_note(nme,clk[0]-1,clk[0],False); clk[0]+=600
    ok("wrong reports for many products: at most two get the extra looks",sum(sweep.short_stay(k) for k in ("hobbit","p1","p2","p3","p4"))==2)
    sweep._SHORT["d"]=None; ok("kept over a restart",len(sweep._short_load()["p1"])==4); open(sweep.SHORT_FILE,"w").write('{"a": [1,2'); sweep._SHORT["d"]=None; ok("a damaged file does no harm",sweep._short_load()=={})
    json.dump({"hobbit":[[clk[0]-22*86400,0]]*5},open(sweep.SHORT_FILE,"w")); sweep._SHORT["d"]=None; ok("three weeks later forgotten",not sweep.short_stay("hobbit"))
