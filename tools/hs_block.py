"""mitmproxy part: what a blocker with the public EasyPrivacy list does to OneSignal - answered empty (204), nothing sent out."""
from mitmproxy import http
import re, os
R = [re.compile(x) for x in (r"onesignal\.com/api/v[^/]*/apps/", r"onesignal\.com/api/v1/sync/", r"onesignal\.com/sdks/OneSignalSDKStyles", r"onesignal\.com/sdks/OneSignalSDKWorker", r"onesignal\.com/webPushAnalytics")]
class B:
    def request(self, f):
        mode = open(os.environ["RK_MODE"]).read().strip()
        rules = R if mode == "all" else R[1:2] if mode == "sync" else []
        if any(r.search(f.request.pretty_url) for r in rules):
            print("BLOCKED", f.request.method, f.request.pretty_url[:110], flush=True)
            f.response = http.Response.make(204)
addons = [B()]
