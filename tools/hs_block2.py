from mitmproxy import http
import re, os
# from the public EasyPrivacy list: the lines that touch these five stores and their check services
R = [re.compile(x, re.I) for x in (r"/akam/1[013]/", r"/akam/[^/]+/pixel_", r"//tmx\.bestbuy\.com", r"walmart\.com/px/PXu6b0qd2S/init\.js", r"//drfdisvc\.walmart\.com", r"//beacon\.walmart\.com", r"//a\.www\.walmart\.com/analytics", r"target\.com/(api/beacon|rum_analytics|telemetry_data)/", r"target\.com/consumers/v1/(ingest/web/eventstream|ttms/events)\?", r"//(s?metrics|smetrics|omniture(-ssl)?)\.(target|walmart|bestbuy)\.com", r"amazon\.com/1/events/", r"amazon\.com/e/xsp/imp", r"/unagi\.amazon\.", r"aax-us-iad\.amazon\.com", r"/perimeterx/px\.", r"\.datadome\.co/", r"imgs\.signifyd\.com", r"google-analytics\.com", r"googletagmanager\.com/gtag", r"quantummetric\.com", r"doubleclick\.net")]
class B:
    def request(self, f):
        if open(os.environ["RK_MODE"]).read().strip() != "rules": return
        u = f.request.pretty_url
        if any(r.search(u) for r in R):
            for n in (os.environ["RK_LOG"], os.environ["RK_LOG"] + ".all"): open(n, "a").write(u[:200] + "\n")
            f.response = http.Response.make(204)
addons = [B()]
