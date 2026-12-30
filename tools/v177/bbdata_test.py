import sys,os,json,time,tempfile; D=os.path.abspath(sys.argv[1]); sys.path.insert(0,D); os.chdir(tempfile.mkdtemp()); import sweep,stock_detect as sd,ground_truth_poller as gp,amazon_buy,hotness
pages=[]; sig=[]; amazon_buy.bb_pdp_check=lambda u: (pages.append(u),{"ok":False})[1]; amazon_buy._signal_one=lambda t,w,*a,**k: sig.append((t,w[:60])); sweep.log=lambda *a: None; hotness.mark=lambda *a,**k: None
S={"6697164":"SEE_DETAILS","6697212":"COMING_SOON","6697224":"SEE_DETAILS","6678107":"SOLD_OUT"}
def graph(sk): return json.dumps({"jsonGraph":{"shop":{"buttonstate":{"v5":{"item":{"skus":{k:{"conditions":{"NONE":{"destinationZipCode":{"10001":{"storeId":{"":{"context":{"cyp":{"addAll":{"false":{"value":{"buttonStateResponseInfos":[{"skuId":k,"buttonState":S[k],"displayText":"x"}]}}}}}}}}}}}} for k in sk}}}}}}})
def fetch(st,pace,u):
    if "priceBlocks" in u: return "["+",".join('{"sku":{"error":"Failed to retrieve price for sku %s: {\\"type\\":\\"ProductNotFoundException\\"}"}}'%k for k in S)+"]","ok"
    return graph(S),"ok"
sweep._fetch=fetch
class P:
    def __getattr__(s,n): return lambda *a,**k: False
rows=[dict(id="bb_"+k,sku=int(k),url="https://www.bestbuy.com/site/%s.p"%k,match_name="Nauctis x",kind="box",max_price=500) for k in S]; st=sweep._state("bestbuy"); st["pace"]=P()
sweep._S["bestbuy"]=st
ok=bad=0
def T(n,v,x=""):
    global ok,bad; ok+=bool(v); bad+=not v; print("PASS" if v else "FAIL",n,x)
for i in range(6): sweep._bestbuy(st,rows); st["rounds"]+=1
F={k:(sweep.FRESH.get("bb_"+k) or {}).get("status") for k in S}
T("on sale / not on sale is told from the small request alone",F=={"6697164":"IN_STOCK","6697212":"OUT_OF_STOCK","6697224":"IN_STOCK","6678107":"OUT_OF_STOCK"},F)
time.sleep(1); T("no product page is opened for it, however often it is asked",pages==[],len(pages))
S["6697212"]="SEE_DETAILS"; [sweep._bestbuy(st,rows) or st.update(rounds=st["rounds"]+1) for _ in range(6)]; time.sleep(.5)
T("the moment COMING_SOON turns into on sale, that one product starts its checkout, once",[s[0] for s in sig]==["bb_6697212"],sig)
S["6697212"]="SOLD_OUT"; [sweep._bestbuy(st,rows) or st.update(rounds=st["rounds"]+1) for _ in range(4)]; T("sold out again is seen",(sweep.FRESH.get("bb_6697212") or {}).get("status")=="OUT_OF_STOCK")
T("the harder looks never run",sweep.sprint("amazon") is False)
print(ok,"pass",bad,"fail")
