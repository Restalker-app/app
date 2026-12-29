"""Restock Buddy as a source (v177): it posts every restock it sees on Bluesky, an open network anyone may read. Two ways, both free and
without an account: the network's own live line (a post arrives by itself, usually within a second) and, while that line is down, its list
of latest posts every few seconds. Only what its posts say is used: product, store, price, open or gone."""
import json, re, threading, time, urllib.request
from datetime import datetime

DID = "did:plc:hxxaws6dbygv66k5nqyfuz67"
LIVE = ("wss://jetstream2.us-east.bsky.network/subscribe", "wss://jetstream1.us-east.bsky.network/subscribe", "wss://jetstream2.us-west.bsky.network/subscribe",
        "wss://jetstream1.us-west.bsky.network/subscribe")
Q = "?wantedCollections=app.bsky.feed.post&wantedDids=" + DID
LIST = "https://public.api.bsky.app/xrpc/app.bsky.feed.getAuthorFeed?actor=" + DID + "&filter=posts_no_replies&limit="
STORES = [("bestbuy", r"best\s?buy"), ("walmart", r"walmart"), ("target", r"\btarget\b"), ("gamestop", r"game\s?stop"), ("amazon", r"amazon"), ("tcgplayer", r"tcg\s?player")]
GONE = re.compile(r"\b(sold out|out of stock|gone|no longer|ended|closed)\b", re.I)


def when(s):
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp()
    except Exception:
        return None


def read(text, created=None):
    """One post -> {name, store, price, open, reseller, at, text} or None."""
    lines = [x.strip() for x in str(text or "").split("\n") if x.strip()]
    if len(lines) < 2:
        return None
    rest = " ".join(lines[1:])
    store = next((k for k, rx in STORES if re.search(rx, rest, re.I)), "")
    if not store:
        return None
    m = re.search(r"\$\s?(\d{1,4}(?:,\d{3})*(?:\.\d\d)?)", rest)
    return dict(name=lines[0], store=store, price=float(m.group(1).replace(",", "")) if m else None, open=not GONE.search(rest),
                reseller=bool(re.search(r"resell", rest, re.I)), at=when(created), text=" | ".join(lines))


def latest(n=5, timeout=10):
    r = urllib.request.Request(LIST + str(n), headers={"User-Agent": "Restalker", "Accept": "application/json"})
    d = json.loads(urllib.request.urlopen(r, timeout=timeout).read())
    return [(p["post"]["uri"].rsplit("/", 1)[-1], p["post"]["record"].get("text", ""), p["post"]["record"].get("createdAt")) for p in d.get("feed", []) if not p.get("reason")]


class Live:
    """tell(post id, text, created, 'live'/'list') for every NEW post, once. Never tells what was posted before it started."""
    def __init__(self, tell, every=5.0, log=lambda s: None):
        self.tell, self.every, self.log, self.seen, self.stop, self.up, self.lock = tell, every, log, {}, False, 0.0, threading.Lock()
        self.start = time.time(); self.lines = 0

    def _new(self, i, text, created, how):
        with self.lock:
            if i in self.seen:
                return
            self.seen[i] = time.time()
            while len(self.seen) > 500:
                self.seen.pop(next(iter(self.seen)))
        t = when(created)
        if t is None or t < self.start - 120:
            return                                     # (history, not news)
        self.tell(i, text, created, how)

    def run_live(self):
        import wsclient
        k = 0; wait = 1.0; cur = None
        while not self.stop:
            w = None
            try:
                w = wsclient.WS(LIVE[k % len(LIVE)] + Q + (f"&cursor={cur - 5_000_000}" if cur else "")); self.lines += 1; wait = 1.0; last = time.time()
                while not self.stop:
                    self.up = time.time()
                    try:
                        m = w.recv(timeout=20)
                    except TimeoutError:
                        m = None
                    if m is None:
                        if time.time() - last > 20: w.ping(); last = time.time()
                        continue
                    d = json.loads(m); cur = d.get("time_us") or cur; c = d.get("commit") or {}
                    if d.get("did") == DID and c.get("operation") == "create" and c.get("collection") == "app.bsky.feed.post":
                        r = c.get("record") or {}
                        if not r.get("reply"): self._new(c.get("rkey"), r.get("text", ""), r.get("createdAt"), "live")
            except Exception as e:
                self.log(f"live line: {type(e).__name__} {str(e)[:120]}")
            finally:
                try: w and w.close()
                except Exception: pass
            self.up = 0.0; k += 1; time.sleep(wait); wait = min(30.0, wait * 2)

    def run_list(self, always=False):
        while not self.stop:
            if always or time.time() - self.up > 45:
                try:
                    for i, t, c in reversed(latest()): self._new(i, t, c, "list")
                except Exception as e:
                    self.log(f"list: {type(e).__name__} {str(e)[:120]}")
            time.sleep(self.every)

    def begin(self):
        for f in (self.run_live, self.run_list): threading.Thread(target=f, daemon=True).start()
