import sys,os,tempfile,random,types; sys.path.insert(0,os.path.abspath(sys.argv[1])); os.chdir(tempfile.mkdtemp()); import sweep,learn,time as rt
clk=[1.8e9]; tm=types.ModuleType("time"); [setattr(tm,k,getattr(rt,k)) for k in dir(rt)]; tm.time=lambda:clk[0]; tm.sleep=lambda x:None; sweep.time=tm; learn.time=tm; sweep.log=lambda *a:None; sweep._save_soon=lambda *a:None
def helpers(block,days):
    """a store that stops several browsers for `block` seconds once an hour or so"""
    h=sweep._hs("amazon"); h.clear(); h.update(off_until=0.0,refusals=[]); shut=0; r=random.Random(2); nxt=clk[0]+3600; off=0; end=clk[0]+days*86400
    while clk[0]<end:
        clk[0]+=20
        if clk[0]>nxt and clk[0]>shut: shut=clk[0]+block; nxt=shut+r.uniform(3000,9000)
        if sweep.helpers_off("amazon"): off+=20; continue
        no=clk[0]<shut; sweep._note_outcome("amazon","chrome",no)
        if no: sweep._note_refusal("amazon","chrome","HTTP 503")
    return learn.rest("Amazon (several browsers reading)",3600)/60,100*off/(days*86400)
ok=bad=0
for m in (15,60):
    learn._D["d"]=None; os.path.exists(learn.FILE) and os.remove(learn.FILE); e,o=helpers(m*60,6); g=m*.4<=e<=m*2.2; ok+=g; bad+=not g; print("PASS" if g else "FAIL",f"a store that stops the extra readers for {m} min: pause now {e:.0f} min; the readers were away {o:.0f} % of the time")
print(ok,"pass",bad,"fail")
