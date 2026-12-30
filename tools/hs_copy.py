import re,base64,requests,time,json
from playwright.sync_api import sync_playwright
ids=set()
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome',headless=False); pg=b.new_page(); pg.on('request',lambda r: ids.update(re.findall(r'onesignal\.com/api/v1/sync/([0-9a-f-]{36})',r.url)))
    for u in ('https://www.hotstock.io/','https://www.hotstock.io/dashboard','https://www.hotstock.io/users/sign_in'):
        try: pg.goto(u,timeout=40000); time.sleep(8)
        except Exception as e: print('ROW',u,str(e)[:80])
    b.close()
print('ROW ids',ids)
for i in ids:
    r=requests.get(f'https://onesignal.com/api/v1/sync/{i}/web?callback=__jp0',timeout=20,headers={'User-Agent':'Mozilla/5.0'}); print('ROW sync',i,r.status_code,len(r.text))
    s=base64.b64encode(r.text.encode()).decode()
    for k in range(0,len(s),900): print('ROW S',k//900,s[k:k+900])
r=requests.get('https://cdn.onesignal.com/sdks/OneSignalSDKWorker.js',timeout=20); print('ROW worker',r.status_code,len(r.text)); s=base64.b64encode(r.text.encode()).decode()
for k in range(0,min(len(s),40000),900): print('ROW W',k//900,s[k:k+900])
