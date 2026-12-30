import sys,os,json,time,tempfile; D=os.path.abspath(sys.argv[1]); src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'bbdata_test.py')).read()
pre=src[:src.index("ok=bad=0")]; exec(pre)
ok=bad=0
def T(n,v,x=""):
    global ok,bad; ok+=bool(v); bad+=not v; print("PASS" if v else "FAIL",n,x)
opened=[]; PAGE={"6697224":"IN_STOCK","6697212":"OUT_OF_STOCK"}
amazon_buy.page_fetch=lambda u,s,t=30: (opened.append(u),("PG"+u,None))[1]
sd.detect_availability=lambda text,url: next((v for k,v in PAGE.items() if k in url),"UNKNOWN")
S.update({"6697164":"SOLD_OUT","6697224":"TAP_TO_RESERVE","6697212":"COMING_SOON","6678107":"SOLD_OUT"})
rnd=lambda n=1:[(sweep._bestbuy(st,rows),st.update(rounds=st["rounds"]+1),time.sleep(.05)) for _ in range(n)]
rnd(40); time.sleep(.4)
T("a stock word never seen before: the page is opened once in 40 looks",len(opened)==1,len(opened)); T("... its page shows a live button: that product starts its checkout at once",[s[0] for s in sig]==["bb_6697224"],sig)
import learn; learn._asked.clear(); rnd(3); time.sleep(.4); T("a second page agrees: the word is known",learn.word("bestbuy","TAP_TO_RESERVE")=="IN_STOCK")
n0=len(opened); learn._asked.clear(); S["6697164"]="TAP_TO_RESERVE"; rnd(20); time.sleep(.3)
T("another product with that word: on sale, without opening any page",(sweep.FRESH.get("bb_6697164") or {}).get("status")=="IN_STOCK" and len(opened)==n0,(len(opened)-n0))
S["6697212"]="NOTIFY_ONLY"; learn._asked.clear(); rnd(5); time.sleep(.3); learn._asked.clear(); rnd(5); time.sleep(.3)
T("a new word for 'not for sale' is learned the same way",learn.word("bestbuy","NOTIFY_ONLY")=="OUT_OF_STOCK" and (sweep.FRESH.get("bb_6697212") or {}).get("status")=="OUT_OF_STOCK")
print(ok,"pass",bad,"fail")
