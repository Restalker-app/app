"""What Best Buy's data (the small request, no page) says of the whole Nauctis line and the three rows his PC cannot read."""
import sys, os, time, subprocess, tempfile, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "cand")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stock_detect as sd
from playwright.sync_api import sync_playwright
S = {"6697212": "Collector Box", "6697164": "Booster Box", "6697224": "Merfolk", "6697226": "Terrors", "6697230": "Blood", "6697231": "Seal", "6697232": "P-Merfolk", "6697233": "P-Terrors", "6697234": "P-Blood", "6697235": "P-Seal", "6697214": "?14", "6697215": "?15", "6686925": "Star Trek pack", "13164547": "Hobbit gift bundle", "6678103": "Hobbit pack", "6678107": "Hobbit box"}
O = "https://www.bestbuy.com"; p = subprocess.Popen([r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", "--remote-debugging-port=9555", f"--user-data-dir={tempfile.mkdtemp()}", "--no-first-run", "about:blank"]); time.sleep(8)
with sync_playwright() as pw:
    pg = pw.chromium.connect_over_cdp("http://127.0.0.1:9555").contexts[0].new_page(); pg.goto(O + "/robots.txt", wait_until="domcontentloaded")
    ask = lambda u: pg.evaluate("async u => { const r = await fetch(u, {credentials:'include', cache:'no-store'}); return [r.status, await r.text()] }", u)
    st, t = ask(O + "/api/3.0/priceBlocks?skus=" + ",".join(S)); a = sd.parse_bestbuy_blocks(t); print("ROW price blocks", st, len(t), flush=True)
    try:
        import urllib.parse as _up
        path = [["shop", "buttonstate", "v5", "item", "skus", [int(x) for x in S], "conditions", "NONE", "destinationZipCode", "10001", "storeId", "", "context", "cyp", "addAll", "false"]]
        u = O + "/api/tcfb/model.json?paths=" + _up.quote(json.dumps(path, separators=(",", ":"))) + "&method=get"; st2, t2 = ask(u); b = sd.parse_bestbuy_blocks(t2); print("ROW button states", st2, len(t2), t2[:200].replace("\n", " "), flush=True)
    except Exception as e: b = {}; print("ROW button states failed", str(e)[:200])
    for k, n in S.items():
        i = t.find(k); print("ROW", k, f"{n:20s}", "price data:", a.get(k), "| button data:", b.get(k), "| raw:", t[i-20:i+110].replace("\n", " ") if k not in a else "", flush=True)
p.kill()
