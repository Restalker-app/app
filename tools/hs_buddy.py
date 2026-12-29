import sys,os,time,threading,collections,json; sys.path.insert(0,os.path.dirname(__file__)); import hs_buddy_mod as b
P=lambda *a: print(*a,flush=True)
try:
    L=b.latest(100); P('list read:',len(L)); C=collections.Counter()
    for i,t,c in L:
        r=b.read(t,c); C[(t.split('\n')[1] if '\n' in t else t)[:110]]+=1
        if r is None: P('NOT READ',repr(t[:200]))
        else: P('POST',c,json.dumps({k:r[k] for k in('name','store','price','open','reseller')}))
    for k,v in C.most_common(60): P('LINE',v,k)
except Exception as e: P('list failed',repr(e))
got={}
def tell(way):
    def f(i,t,c,how):
        now=time.time(); got.setdefault(i,{})[way]=now-b.when(c); P('ARRIVED',way,how,i,c,f'{now-b.when(c):.2f} s after it was written |',t.replace('\n',' | ')[:160])
    return f
A=b.Live(tell('line'),log=lambda s:P('line log',s)); B=b.Live(tell('list'),every=3,log=lambda s:P('list log',s))
threading.Thread(target=A.run_live,daemon=True).start(); threading.Thread(target=B.run_list,args=(True,),daemon=True).start()
T=time.time()
while time.time()-T<int(sys.argv[1]):
    time.sleep(60)
    if int(time.time()-T)%300<60: P('alive',int(time.time()-T),'line up' if time.time()-A.up<45 else 'line down',A.lines,'posts',len(got))
P('RESULT',json.dumps(got))
