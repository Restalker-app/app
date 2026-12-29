"""The product-by-store table: which products are watched at which stores, and the on/off switches.

  * one ROW per product (a set + a kind: box / pack / bundle), one COLUMN per store, a cell = the product's link(s) at that store (blank =
    not sold there, not watched). v109: a store can sell one product on SEVERAL pages (Amazon often has 2-3 listings of one box) - they all
    stay in that one cell, each read and bought on its own (one purchase per product still holds across all of them)
  * switch on a row  -> that product is on/off at every store
  * switch on a column -> that store is on/off for every product
  * switch in a cell -> that one link only
  A link is watched only when ALL of its switches are on. Switches take effect at once (the checkers ask is_off() before every look).
  * ONE price cap per row, the same at every store.
The switches live in ui_state.yaml; the links stay in targets.yaml (nothing else about a product changes).
"""
import os, re, threading, time
import yaml
import products
import msrp

VERSION = "v176"
UI_PATH = "ui_state.yaml"
STORE_ORDER = ["tcg", "amazon", "target", "walmart", "bestbuy", "gamestop"]          # v46: TCG (a price index, not a shop) sits right after the price cap
STORE_NAMES = {"tcg": "TCG", "amazon": "Amazon", "target": "Target", "walmart": "Walmart", "bestbuy": "Best Buy", "gamestop": "GameStop"}
SET_ORDER = ["the hobbit", "reality fracture", "star trek"]
KIND_ORDER = {"box": 0, "pack": 1, "bundle": 2}
# v55: groups. The current sets (SET_ORDER) are each a group of their own; every older set is grouped by the year it came out (US release).
RELEASE_YEAR = {
    "secrets of strixhaven": 2026, "lorwyn eclipsed": 2026, "avatar the last airbender": 2025, "spider-man": 2025, "marvel's spider-man": 2025,
    "edge of eternities": 2025, "final fantasy": 2025, "tarkir dragonstorm": 2025, "aetherdrift": 2025, "innistrad remastered": 2025,
    "foundations": 2024, "duskmourn": 2024, "duskmourn house of horror": 2024, "bloomburrow": 2024, "assassin's creed": 2024,
    "modern horizons 3": 2024, "outlaws of thunder junction": 2024, "fallout": 2024, "murders at karlov manor": 2024, "ravnica remastered": 2024,
    "the lost caverns of ixalan": 2023, "lost caverns of ixalan": 2023, "doctor who": 2023, "wilds of eldraine": 2023, "commander masters": 2023,
    "the lord of the rings tales of middle-earth": 2023, "lord of the rings tales of middle-earth": 2023, "march of the machine": 2023,
    "phyrexia all will be one": 2023, "dominaria remastered": 2023,
    "the brothers' war": 2022, "the brothers war": 2022, "unfinity": 2022, "warhammer 40,000": 2022, "warhammer 40000": 2022,
    "dominaria united": 2022, "double masters 2022": 2022, "commander legends battle for baldur's gate": 2022, "streets of new capenna": 2022,
    "kamigawa neon dynasty": 2022, "innistrad crimson vow": 2021, "innistrad midnight hunt": 2021, "adventures in the forgotten realms": 2021,
    "modern horizons 2": 2021, "strixhaven": 2021, "strixhaven school of mages": 2021, "time spiral remastered": 2021, "kaldheim": 2021,
    "commander legends": 2020, "zendikar rising": 2020, "double masters": 2020, "core set 2021": 2020, "ikoria": 2020,
    "ikoria lair of behemoths": 2020, "theros beyond death": 2020, "throne of eldraine": 2019, "core set 2020": 2019,
    "modern horizons": 2019, "war of the spark": 2019, "ravnica allegiance": 2019,
}


def group_of(theme, today=None):
    """(sort order, group name) of a set: its RELEASE YEAR ("2026"), newest year first; no known date -> "Other products", last.
    v118b (owner 2026-11-14: "I want all products to be grouped by the release year, regardless of the current date. They should have a
    sub group based on set so that the year or set can be toggled on and off. This should simply be a hierarchy nesting exercise for the
    UI"): the page nests each set under its year (the set is the product's title). v118 had folded sets into a year only after Dec 1;
    until v117 three sets were named by hand. today: kept for older callers (no longer used)."""
    import release_dates
    d, _how = release_dates.date_of(theme, RELEASE_YEAR)
    if d is None:
        return ((1, 0), "Other products")          # (no release date known: a misspelled set, card sleeves, cables...)
    return ((0, -d.year), str(d.year))


def theme_order(theme):
    """The order of a set inside its group: newest first."""
    import release_dates
    d, _how = release_dates.date_of(theme, RELEASE_YEAR)
    return -d.toordinal() if d else 0
KIND_LABEL = {"box": "Collector Booster Box", "pack": "Single Collector Booster"}
# the choices offered when a product is added (box / pack / bundle are built in; more can be made in the table: "+ New category...")
KIND_CHOICES = [("box", "Collector Booster Box"), ("pack", "Single collector pack"), ("bundle", "Bundle"),
                ("play_booster_box", "Play Booster Box"), ("commander_deck", "Commander Deck")]
STORE_DEFAULTS = {"tcg": {"fetch_mode": "http", "interval_sec": 600.0}, "target": {"fetch_mode": "http", "interval_sec": 1.0}, "walmart": {"fetch_mode": "http", "interval_sec": 15.0},
                  "amazon": {"fetch_mode": "browser", "interval_sec": 5.0}, "bestbuy": {"fetch_mode": "browser", "interval_sec": 2.5},
                  "gamestop": {"fetch_mode": "browser", "interval_sec": 5.0}}
GENERIC_STORE = {"fetch_mode": "browser", "interval_sec": 5.0}
INDEX_STORES = ("tcg",)                       # columns that show a reference price (never watched for stock, no alerts)
BUILTIN_ALIAS = {"tcgplayer": "tcg"}          # tcgplayer.com links always belong to the TCG column

LOCK = threading.RLock()
UI = {"products_off": set(), "stores_off": set(), "cells_off": set(), "extra_products": [], "extra_stores": [], "caps_unified": False, "gaming": False,
      "gaming_mode": "auto", "extra_kinds": [], "msrp": {}, "push_dismissed": [], "searched": {}, "store_alias": {}, "load_profile": "balanced", "bad_links": {}}
REV = [0]          # goes up whenever the table's content changed behind the page's back (a picture arrived, a link was found); the page then redraws


def bump():
    REV[0] += 1


# ------------------------------------------------------------------ naming

def host_key(url):
    """The store name taken from a web address (www.starcitygames.com -> starcitygames), before any column name you gave it."""
    url = url or ""
    host = url.lower().split("/")[2] if "//" in url else url.lower()
    parts = [p for p in host.split(".") if p not in ("www", "com", "net", "org", "co", "us")]
    return parts[-1] if parts else host


def store_of(t):
    """The table column a link belongs to: its web-address name, unless you told the program that this address is the column you added
    (a column called 'Star City' takes starcitygames.com links)."""
    k = host_key(t.get("url") or "")
    if k in BUILTIN_ALIAS:
        return BUILTIN_ALIAS[k]
    return UI.get("store_alias", {}).get(k, k)


def add_alias(host, column):
    """Links of this web-address name go into this column from now on."""
    if not host or not column or host == column:
        return
    with LOCK:
        UI.setdefault("store_alias", {})[host] = column
    save_ui()


def column_takes(column, url):
    """True when a link may be saved into this column: it is from that store, or the column is one you added yourself (any web address is
    then taken, and remembered as belonging to it). The five built-in stores never take another store's link."""
    hk = host_key(url)
    if store_of({"url": url}) == column or hk == column:
        return True
    with LOCK:
        mine = column in UI["extra_stores"]
    if mine:
        add_alias(hk, column)
        return True
    return False


def store_name(key):
    return STORE_NAMES.get(key, key.replace("_", " ").title())


_KEY_CACHE = {}


def key_of(t):
    ck = (t.get("match_name", ""), t.get("kind", ""), t.get("line") or 0)
    k = _KEY_CACHE.get(ck)
    if k is None:
        k = f"{products.theme_of(t)}{line_mark(t.get('line'))}|{products.kind_of(t)}"
        _KEY_CACHE[ck] = k
    return k


# v174 (owner 2026-12-22: "products with 2 different listings may live on separate lines in both programs and be checked individually"):
# a page can have a LINE of its own - the same product (same name, checked by the same words) in a second row. Its number stands in the
# row's key behind the set's name ("the hobbit~2|box"); everything that asks for the set gets the name without it.
_LINE = re.compile(r"~(\d+)$")


def line_mark(n):
    try:
        return f"~{int(n)}" if n and int(n) > 1 else ""
    except (TypeError, ValueError):
        return ""


def line_of(key):
    m = _LINE.search((key or "").partition("|")[0])
    return int(m.group(1)) if m else 1


def split_key(key):
    theme, _, kind = key.partition("|")
    return _LINE.sub("", theme), kind or "box"


def title_of(theme):
    return " ".join(w.capitalize() if w not in ("the", "of", "and") else w for w in theme.split()).replace("The ", "The ", 1) if not theme.startswith("the ") else "The " + " ".join(w.capitalize() for w in theme[4:].split())


def kind_options():
    """[(slug, label)] offered in the add-product box: the built-in ones, the ready-made ones, then the ones you made."""
    out = list(KIND_CHOICES)
    have = {k for k, _ in out}
    for s, l in CENTRAL_KINDS:
        if s not in have:
            out.append((s, l)); have.add(s)
    with LOCK:
        for e in UI["extra_kinds"]:
            if e["slug"] not in have:
                out.append((e["slug"], e.get("label") or e["slug"].replace("_", " ").title()))
                have.add(e["slug"])
    return out


CENTRAL_KINDS = []            # v174: the categories of the central settings file (every PC gets the same list) - [(slug, label)]


def take_central_kinds(rows):
    """The categories everybody is offered, from the central settings ([[slug, label], ...]); anything odd is left out."""
    out = []
    for r in (rows or [])[:60]:
        try:
            s, l = str(r[0]), re.sub(r"\s+", " ", str(r[1])).strip()[:40]
        except Exception:
            continue
        if re.fullmatch(r"[a-z][a-z0-9_]{1,39}", s) and l:
            out.append((s, l))
    if out and out != CENTRAL_KINDS:
        CENTRAL_KINDS[:] = out
        bump()
    return len(out)


def kinds_in_use(targets):
    with LOCK:
        ex = [e.get("kind", "box") for e in UI["extra_products"]]
    return {products.kind_of(t) for t in targets if t.get("active", True)} | set(ex)


def kind_edit(targets, slug_, label=None):
    """Your own category: renamed (label) or removed (label None). -> (ok, message). One that a product still has is never removed."""
    with LOCK:
        mine = next((e for e in UI["extra_kinds"] if e["slug"] == slug_), None)
    if mine is None:
        return False, "Only a category you made yourself can be changed."
    if label is None:
        if slug_ in kinds_in_use(targets):
            return False, f"A product still has the category \"{mine.get('label')}\" - give that product another category first."
        with LOCK:
            UI["extra_kinds"] = [e for e in UI["extra_kinds"] if e["slug"] != slug_]
        save_ui(); bump()
        return True, f"Category \"{mine.get('label')}\" removed."
    label = re.sub(r"\s+", " ", str(label)).strip()[:40]
    if not label:
        return False, "Type the new name first."
    if any(l.lower() == label.lower() and k != slug_ for k, l in kind_options()):
        return False, "There is a category with that name already."
    with LOCK:
        mine["label"] = label
    save_ui(); bump()
    return True, f"Category renamed to \"{label}\"."


def kind_label(kind):
    for k, lab in kind_options():
        if k == kind:
            return lab
    return kind.replace("_", " ").title()


def kind_rank(kind):
    if kind in KIND_ORDER:
        return KIND_ORDER[kind]
    for i, (k, _) in enumerate(kind_options()):
        if k == kind:
            return 3 + i
    return 99


def add_kind(label):
    """Makes (or finds) a category. Returns its slug, or None when the name is empty."""
    label = re.sub(r"\s+", " ", (label or "").strip())[:40]
    slug_ = re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_")
    if not slug_:
        return None
    if not slug_[0].isalpha():
        slug_ = "k_" + slug_
    if len(slug_) < 2:
        slug_ += "_x"
    slug_ = slug_[:40]
    for k, lab in kind_options():
        if k == slug_ or lab.lower() == label.lower():
            return k
    with LOCK:
        UI["extra_kinds"].append({"slug": slug_, "label": label})
    save_ui()
    return slug_


def label_of(kind, match_name=""):
    if kind in KIND_LABEL:
        return KIND_LABEL[kind]
    if products.is_custom(kind):
        return kind_label(kind)
    theme = products.theme_of(match_name)
    rest = products.norm(match_name)
    rest = rest[len(theme):].strip() if rest.startswith(theme) else rest
    return " ".join(w.capitalize() for w in rest.split()) or "Bundle"


def slug(text):
    return re.sub(r"[^a-z0-9]+", "_", (text or "").lower()).strip("_")


# ------------------------------------------------------------------ v174: favorites, "Move to set", messages snoozed, watch hours

def _stamp():
    return round(time.time(), 1)


def is_fav(key):
    with LOCK:
        return bool((UI.get("fav") or {}).get(key, (0, 0))[0])


def set_fav(key, on, at=None):
    with LOCK:
        UI.setdefault("fav", {})[key] = [1 if on else 0, at or _stamp()]
    save_ui()
    bump()


def clean_set(name):
    return re.sub(r"\s+", " ", re.sub(r"[<>|~]", " ", str(name or ""))).strip()[:60]


def moved_to(key):
    """The set you moved this product to, or "" (it stays in the set of its own name)."""
    with LOCK:
        v = (UI.get("setto") or {}).get(key)
    return str(v[0]) if v and v[0] else ""


def move_to_set(key, name, at=None):
    """v174 (owner: "I want to be able to move every product to a set ... also when entering a new product"): the product is SHOWN under
    that set - only where it stands changes; its name, its links, what the program checks and its history stay as they are.
    "" = back to the set of its own name."""
    name = clean_set(name)
    theme, _k = split_key(key)
    if name and products.norm(name) == products.norm(title_of(theme)):
        name = ""
    with LOCK:
        UI.setdefault("setto", {})[key] = [name, at or _stamp()]
    save_ui()
    bump()
    return name


def place_of(key):
    """Where a product stands in the table: (group order, group name, order of its set inside the group, the set's name)."""
    theme, _k = split_key(key)
    to = moved_to(key)
    if not to:
        g = group_of(theme)
        return g[0], g[1], theme_order(theme), title_of(theme)
    th = re.sub(r"\s+", " ", to.lower()).strip()
    g = group_of(th)
    if g[1] == "Other products":          # (a set you named yourself: it stands in the year of the product's own set, when that is known)
        g0 = group_of(theme)
        return g0[0], g0[1], theme_order(theme), to
    return g[0], g[1], theme_order(th), to


def set_names(targets=None):
    """The sets offered by "Move to set": every set of the table, by name."""
    names = {}
    with LOCK:
        keys = [e["key"] for e in UI["extra_products"]]
    for k in [key_of(t) for t in (targets or []) if t.get("active", True)] + keys:
        n = place_of(k)[3]
        names.setdefault(n.lower(), n)
    return sorted(names.values(), key=str.lower)


def short_label(theme, title, label):
    """Inside a set the line says only what the set's name does not say already."""
    own = title_of(theme)
    if own.lower() == title.lower():
        return label
    have = set(products.norm(title).split())
    rest = [w for w in own.split() if products.norm(w) and products.norm(w) not in have]
    return (" ".join(rest) + " " + label).strip()


SNOOZE_FOR = 3 * 3600.0          # the app's own "Snooze 3 h"


def snoozed_until():
    try:
        u = float(UI.get("snooze") or 0)
    except (TypeError, ValueError):
        u = 0.0
    return u if u > time.time() else 0.0


def snooze(on):
    with LOCK:
        UI["snooze"] = round(time.time() + SNOOZE_FOR) if on else 0
    save_ui()


def hours():
    """Your watch hours: {"on", "from", "to"} - minutes since midnight, this PC's clock."""
    h = UI.get("hours") or {}
    return {"on": bool(h.get("on")), "from": int(h.get("from", 8 * 60)) % 1440, "to": int(h.get("to", 23 * 60)) % 1440}


def set_hours(on, a, b):
    with LOCK:
        UI["hours"] = {"on": bool(on), "from": int(a) % 1440, "to": int(b) % 1440}
    save_ui()


def inside_hours(now=None):
    h = hours()
    if not h["on"] or h["from"] == h["to"]:
        return True
    lt = time.localtime(now if now is not None else time.time())
    m = lt.tm_hour * 60 + lt.tm_min
    return h["from"] <= m < h["to"] if h["from"] < h["to"] else (m >= h["from"] or m < h["to"])


def hour_word(m):
    return f"{(m // 60) % 12 or 12}:{m % 60:02d} {'am' if m < 720 else 'pm'}"


# ------------------------------------------------------------------ the switches

NEVER_CAP = 0.01          # v171: the "cap" of a product that has neither a cap nor a known MSRP - nothing is ever at or under it
_ACAP = {}                # product key -> (time, MSRP or 0): asked at every look, so kept for a minute


def no_cap(t):
    """v171: this link's product has no price cap (none typed yet, or one of the central list that waits for one)."""
    return bool(t.get("needs_cap")) or t.get("max_price") in (None, "", 0)


def alert_cap(t):
    """v171 (the owner's rule, 2026-12-06): the price a product must be at or under to count as "in stock" for you - your cap; without
    a cap its MSRP (the one exception: a restock at or under MSRP is told once); with neither, nothing (NEVER_CAP). A product without
    a cap is still watched and shared with the other Restalkers - it is never bought (the buyers go by the typed cap alone)."""
    if not no_cap(t):
        try:
            return float(t["max_price"])
        except (TypeError, ValueError):
            pass
    k = key_of(t)
    now = time.time()
    c = _ACAP.get(k)
    if not c or now - c[0] > 60.0:
        try:
            mi = msrp.for_row(k, {})          # (the published or calculated MSRP - the one the MSRP column shows; never a typed value)
            v = float(mi["value"]) if mi and mi.get("value") else 0.0
        except Exception:
            v = 0.0
        _ACAP[k] = c = (now, v)
    return c[1] if c[1] > 0 else NEVER_CAP


def is_muted(key):
    """v171: you muted this product - no restock or price-drop message; watching, sharing and buying are untouched."""
    with LOCK:
        return key in UI.get("muted", ())


def set_muted(key, on):
    with LOCK:
        (UI.setdefault("muted", set()).add if on else UI.setdefault("muted", set()).discard)(key)
    save_ui()
    bump()


def nocap_sign_clear(key):
    """v171: you cleared the "no price cap" sign of a product (it comes back when a cap is typed and removed again)."""
    with LOCK:
        UI.setdefault("nocap_ok", set()).add(key)
    save_ui()
    bump()


# v171 (the owner, 2026-12-07): a product that is switched off is not looked at by this PC - it shows what the network last saw.
# Only when the network has nothing for it (or you press "check now"), its page is read ONCE: the link's id stands here until that
# one reading is in (or its time is up). The link stays switched off for everything else (messages, buying, the phones).
ONCE = {}                 # link id -> [until when, tries]
ONCE_TRIES = 3


def once(tid):
    d = ONCE.get(tid)
    return bool(d) and time.time() < d[0]


def once_add(tid, secs=180.0):
    ONCE[tid] = [time.time() + float(secs), 0]


def once_note(tid, answered):
    """The one reading of a switched-off link came back (answered: it said in stock / out of stock). -> True when it is finished."""
    d = ONCE.get(tid)
    if not d:
        return False
    d[1] += 1
    if answered or d[1] >= ONCE_TRIES:
        ONCE.pop(tid, None)
        return True
    return False


def not_read(t):
    """True when this link is not to be read now: switched off, and not waiting for its one reading."""
    if not t.get("active", True):
        return True
    return is_off(t) and not once(t.get("id"))


def is_off(t):
    """True when this link must not be looked at right now (any of its switches is off).
    (Until v170 a product without a price cap was not looked at either. v171: it is watched and shared like every other - it only
    sends no message, see alert_cap.)"""
    if not t.get("active", True):
        return True
    with LOCK:
        if store_of(t) == "tcg":                  # v58: the TCG price has no switches (read for every product, every 2 hours)
            return False
        return (store_of(t) in UI["stores_off"] or key_of(t) in UI["products_off"] or t.get("id") in UI["cells_off"])


def load_ui(path=None):
    path = path or UI_PATH
    d = {}
    try:
        with open(path, encoding="utf-8") as f:
            d = yaml.safe_load(f) or {}
    except Exception:
        d = {}
    with LOCK:
        UI["products_off"] = set(d.get("products_off") or [])
        UI["muted"] = set(d.get("muted") or [])                   # v171
        UI["nocap_ok"] = set(d.get("nocap_ok") or [])             # v171: products whose "no price cap" sign you cleared
        UI["fav"] = {str(k): [int(bool(v[0])), float(v[1])] for k, v in (d.get("fav") or {}).items() if isinstance(v, list) and len(v) == 2}      # v174
        UI["setto"] = {str(k): [str(v[0] or ""), float(v[1])] for k, v in (d.get("setto") or {}).items() if isinstance(v, list) and len(v) == 2}
        for k, v in (d.get("bb_num") or {}).items():
            bb_note(f"https://www.bestbuy.com/product/x/{k}", v)
        UI["pages_at"] = {str(k): float(v) for k, v in (d.get("pages_at") or {}).items() if isinstance(v, (int, float))}
        UI["snooze"] = d.get("snooze") or 0
        UI["hours_now"] = d.get("hours_now") or 0
        UI["hours"] = d.get("hours") if isinstance(d.get("hours"), dict) else {}
        UI["stores_off"] = set(d.get("stores_off") or [])
        UI["cells_off"] = set(d.get("cells_off") or [])
        UI["extra_products"] = list(d.get("extra_products") or [])
        UI["extra_stores"] = [x for x in (d.get("extra_stores") or []) if x not in STORE_ORDER]       # (v46: "tcg" is a built-in column now)
        UI["caps_unified"] = bool(d.get("caps_unified"))
        UI["gaming"] = bool(d.get("gaming"))
        gm = d.get("gaming_mode")
        UI["gaming_mode"] = gm if gm in ("auto", "on", "off") else ("on" if d.get("gaming") else "auto")
        UI["extra_kinds"] = [dict(k) for k in (d.get("extra_kinds") or []) if isinstance(k, dict) and k.get("slug")]
        UI["msrp"] = {str(k): v for k, v in (d.get("msrp") or {}).items()}
        UI["push_dismissed"] = list(d.get("push_dismissed") or [])
        UI["searched"] = {str(k): dict(v) for k, v in (d.get("searched") or {}).items() if isinstance(v, dict)}
        UI["store_alias"] = {str(k): str(v) for k, v in (d.get("store_alias") or {}).items()}
        UI["bad_links"] = {str(k): {str(s): [str(u) for u in (v or [])][-20:] for s, v in (m or {}).items()} for k, m in (d.get("bad_links") or {}).items() if isinstance(m, dict)}
        lp = d.get("load_profile")
        UI["load_profile"] = lp if lp in ("full", "balanced", "light", "minimum") else "balanced"
        UI["restored_v58"] = bool(d.get("restored_v58"))
        UI["nocap_off_v171"] = bool(d.get("nocap_off_v171"))
        migrate = not UI["restored_v58"]
        if migrate:
            # v58 (diagnostics 57): store squares were switched off by the program's link check (a bare "Amazon.com" page looked like
            # a wrong product) - not by you. Every store square is switched ON again once. Your product and store-column choices stay.
            UI["restored_v58"] = True
            UI["cells_restored"] = sorted(UI["cells_off"])
            UI["cells_off"] = set()
            UI["stores_off"].discard("tcg")
    if migrate:
        save_ui(path)


def save_ui(path=None):
    path = path or UI_PATH
    with LOCK:
        d = {"products_off": sorted(UI["products_off"]), "stores_off": sorted(UI["stores_off"]), "cells_off": sorted(UI["cells_off"]),
             "extra_products": UI["extra_products"], "extra_stores": UI["extra_stores"], "caps_unified": UI["caps_unified"], "gaming": UI["gaming"],
             "gaming_mode": UI["gaming_mode"], "extra_kinds": UI["extra_kinds"], "msrp": UI["msrp"], "push_dismissed": UI["push_dismissed"],
             "searched": UI["searched"], "store_alias": UI["store_alias"], "load_profile": UI.get("load_profile", "balanced"), "bad_links": UI.get("bad_links") or {},
             "restored_v58": bool(UI.get("restored_v58")), "muted": sorted(UI.get("muted") or ()), "nocap_ok": sorted(UI.get("nocap_ok") or ()),
             "nocap_off_v171": bool(UI.get("nocap_off_v171")), "fav": UI.get("fav") or {}, "setto": UI.get("setto") or {},
             "snooze": UI.get("snooze") or 0, "hours": UI.get("hours") or {}, "pages_at": UI.get("pages_at") or {}, "bb_num": dict(BB_NUM), "hours_now": UI.get("hours_now") or 0}
    try:
        with open(path, "w", encoding="utf-8") as f:
            yaml.safe_dump(d, f, sort_keys=False, allow_unicode=True)
    except Exception:
        pass


def _flip(group, item, on):
    with LOCK:
        (UI[group].discard if on else UI[group].add)(item)
    save_ui()


def set_product(key, on):
    _flip("products_off", key, on)


def set_store(store, on):
    _flip("stores_off", store, on)


def set_cell(tid, on):
    _flip("cells_off", tid, on)


# ------------------------------------------------------------------ the table

def build(targets):
    """The table as plain data: stores (columns), products (rows) with one cell per store (None = blank)."""
    with LOCK:
        ui = {k: (set(v) if isinstance(v, set) else list(v) if isinstance(v, list) else v) for k, v in UI.items()}
    live = [t for t in targets if t.get("active", True)]           # active:false = retired (kept in the file, not shown here)
    stores = list(STORE_ORDER)
    for t in live:
        s = store_of(t)
        if s not in stores:
            stores.append(s)
    for s in ui["extra_stores"]:
        if s not in stores:
            stores.append(s)
    rows = {}
    for t in live:
        k = key_of(t)
        r = rows.setdefault(k, {"key": k, "match_name": t.get("match_name", ""), "kind": products.kind_of(t), "cells": {}, "more": {}, "cap": None, "user": False})
        s_ = store_of(t)
        if s_ in r["cells"] and not (r["cells"][s_].get("extra_link") and not t.get("extra_link")):
            r["more"].setdefault(s_, []).append(t)                     # v109: another page of this product at this store
        else:
            if s_ in r["cells"]:
                r["more"].setdefault(s_, []).insert(0, r["cells"][s_])
            r["cells"][s_] = t
    for e in ui["extra_products"]:
        r = rows.setdefault(e["key"], {"key": e["key"], "match_name": e.get("match_name", ""), "kind": e.get("kind", "box"), "cells": {}, "more": {}, "cap": e.get("max_price"), "user": True})
        r["user"] = True
    out = []
    gcache = {}
    pof = lambda k_: gcache[k_] if k_ in gcache else gcache.setdefault(k_, place_of(k_))
    for k, r in sorted(rows.items(), key=lambda kv: (pof(kv[0])[0], pof(kv[0])[2], pof(kv[0])[3].lower(), kind_rank(split_key(kv[0])[1]), kv[0])):
        theme, kind = split_key(k)
        caps = [c["max_price"] for c in list(r["cells"].values()) + [m for ms in r["more"].values() for m in ms] if c.get("max_price") is not None]
        cap = min(caps) if caps else r["cap"]
        cells = {}
        for s in stores:
            t = r["cells"].get(s)
            if t is None:
                cells[s] = None
                continue
            one = lambda t: {"id": t["id"], "url": t.get("url", ""), "cell_on": t["id"] not in ui["cells_off"], "tier": t.get("tier", "core"),
                             "found": bool(t.get("found_by")), "found_by": t.get("found_by") or "", "index": s in INDEX_STORES}
            cells[s] = one(t)
            cells[s]["more"] = [one(m) for m in r["more"].get(s, [])]
        ids = [c["id"] for c in cells.values() if c] + [m["id"] for c in cells.values() if c for m in c.get("more", [])]
        mi = msrp.for_row(k, {})            # the MSRP column is fixed (published or calculated); it is not editable
        sn = msrp.seen(ids) if ids else {}
        sr = ui["searched"].get(k) or {}
        lab = label_of(kind, r["match_name"])
        title = pof(k)[3]
        out.append({"key": k, "title": title, "label": short_label(theme, title, lab) + (f" (listing {line_of(k)})" if line_of(k) > 1 else ""), "kind": kind, "on": k not in ui["products_off"],
                    "name": (title_of(theme) + " " + lab).strip(), "moved": moved_to(k), "fav": bool((ui.get("fav") or {}).get(k, (0, 0))[0]),
                    "muted": k in (ui.get("muted") or ()), "group": pof(k)[1],
                    "cap": cap, "cells": cells, "user": r["user"], "msrp": mi, "seen": sn, "searched": sr})
    return {"stores": [{"key": s, "name": store_name(s), "on": s not in ui["stores_off"],
                        "count": sum(1 for p in out if p["cells"].get(s))} for s in stores], "products": out}


# ------------------------------------------------------------------ changes (all return what they did; the caller saves targets.yaml)

def sku_from_url(url):
    m = (re.search(r"/sku/(\d{6,8})", url or "") or re.search(r"/site/(\d{6,8})\.p", url or "") or re.search(r"[?&]skuId=(\d{6,8})", url or "")
         or re.search(r"/product/-/(\d{6,8})(?:[/?#]|$)", url or ""))
    return int(m.group(1)) if m else None


# ---- v175: Best Buy's product numbers. Best Buy answers for all products in one small request - by NUMBER. Its newer page addresses end
# in a code of their own (JJ8VP7KQ2T) and mostly carry no number; without it a product can only be read by its whole page, and that page
# Best Buy refuses (the owner's PC, 2026-12-20 to 28: Star Trek pack, Nauctis box and Hobbit gift bundle never read at Best Buy - the
# gift bundle lost the number it had when a linked phone sent the same page's address without it). So code and number are kept together:
# from every address that carries both, from Restalker's central list, and from what was learned - and a link without a number gets it.
BB_NUM = {}                    # page code -> number


def bb_code(url):
    m = re.search(r"bestbuy\.com/.*?/(JJ[0-9A-Z]{7,10})(?:[/?#]|$)", str(url or ""), re.I)
    return m.group(1).upper() if m else None


def bb_note(url, sku=None):
    """Keeps the number of a page code. -> True when it is new."""
    c, n = bb_code(url), sku or sku_from_url(url)
    try:
        n = int(n)
    except Exception:
        return False
    if not c or not 100000 <= n <= 99999999 or BB_NUM.get(c) == n:
        return False
    BB_NUM[c] = n
    return True


def bb_fill(targets):
    """Every Best Buy link without its number gets it (when it is known). -> how many got one."""
    k = 0
    for t in targets or []:
        try:
            u = str(t.get("url") or "")
            if "bestbuy.com" not in u:
                continue
            if t.get("sku"):
                bb_note(u, t["sku"])
                continue
            n = sku_from_url(u) or BB_NUM.get(bb_code(u) or "")
            if n:
                t["sku"] = int(n)
                k += 1
        except Exception:
            continue
    return k


def take_central_bb(data):
    """From the central list: "bb" ({code: number}) and every product page that carries both. -> how many are new."""
    k = 0
    if not isinstance(data, dict):
        return 0
    for c, n in list((data.get("bb") or {}).items())[:3000] if isinstance(data.get("bb"), dict) else []:
        k += bool(bb_note(f"https://www.bestbuy.com/product/x/{c}", n))
    for p in (data.get("products") or [])[:3000]:
        for x in (p.get("sx") or []) if isinstance(p, dict) else []:
            if isinstance(x, dict) and "bestbuy.com" in str(x.get("u") or ""):
                k += bool(bb_note(x["u"]))
    if k:
        save_ui()
    return k


def own_line(targets, tid):
    """v174: the page `tid` leaves the square it shares with other pages and gets a line of its own (the same product: name, category,
    cap stay). -> (new key, its target) or (None, None)."""
    t = next((x for x in targets if x.get("id") == tid), None)
    if t is None:
        return None, None
    key, store = key_of(t), store_of(t)
    if len([x for x in targets if key_of(x) == key and store_of(x) == store and x.get("active", True)]) < 2:
        return None, None
    theme, kind = split_key(key)
    used = {line_of(key_of(x)) for x in targets if split_key(key_of(x)) == (theme, kind)}
    t["line"] = next(n for n in range(2, 200) if n not in used)
    t.pop("extra_link", None)
    nk = key_of(t)
    with LOCK:
        if key in UI["products_off"]:
            UI["products_off"].add(nk)
        for d in ("fav", "setto"):
            if key in (UI.get(d) or {}):
                UI[d][nk] = list(UI[d][key])
        if key in (UI.get("muted") or ()):
            UI["muted"].add(nk)
    save_ui()
    bump()
    return nk, t


LAST_ACTIVATED = [0]


def set_cap(targets, key, cap):
    """Sets the cap of a product at every store. Links that were waiting for a cap (needs_cap) start being watched."""
    n = 0
    LAST_ACTIVATED[0] = 0
    for t in targets:
        if key_of(t) == key:
            t["max_price"] = cap
            if t.get("needs_cap"):
                t.pop("needs_cap", None)
                LAST_ACTIVATED[0] += 1
            n += 1
    with LOCK:
        UI.setdefault("nocap_ok", set()).discard(key)          # (v171: a cleared "no cap" sign is forgotten - it would show again without a cap)
    with LOCK:
        for e in UI["extra_products"]:
            if e["key"] == key:
                e["max_price"] = cap
    save_ui()
    return n


def unify_caps(targets):
    """One cap per product: the LOWEST one in use. Returns how many links changed."""
    by = {}
    for t in targets:
        if t.get("max_price") is not None and t.get("active", True):
            by.setdefault(key_of(t), []).append(t)
    changed = 0
    for k, ts in by.items():
        low = min(float(t["max_price"]) for t in ts)
        for t in ts:
            if float(t["max_price"]) != low:
                t["max_price"] = low
                changed += 1
    return changed


MAX_LINKS = 4                 # v109: links of one product at one store (one cell)


def same_page(a, b):
    """v109: two links are the same product page (Amazon: the same product number; else the same address without its extras)."""
    ra = re.search(r"/(?:dp|gp/product)/(B0[A-Z0-9]{8})", a or "", re.I)
    rb = re.search(r"/(?:dp|gp/product)/(B0[A-Z0-9]{8})", b or "", re.I)
    if ra and rb:
        return ra.group(1).upper() == rb.group(1).upper()
    return link_norm(a) == link_norm(b)


def new_link(targets, key, store, url, found_by=None, extra=False):
    """Builds the target for a blank cell (or None when the row already has a link at that store).
    found_by: 'search' when the program found the link itself (the table then marks it so you can check it).
    extra (v109): one MORE page of this product at this store (same cell) - None when that page is there already or the cell is full."""
    here = [t for t in targets if key_of(t) == key and store_of(t) == store and t.get("active", True)]
    if here and not extra:
        return None
    if extra and (any(same_page(t.get("url", ""), url) for t in here) or len(here) >= MAX_LINKS):
        return None
    sib = next((t for t in targets if key_of(t) == key and t.get("active", True)), None)
    with LOCK:
        xp = next((e for e in UI["extra_products"] if e["key"] == key), None)
    base = sib or xp or {}
    theme, kind = split_key(key)
    suffix = sib["id"].split("_", 1)[1] if sib and "_" in sib["id"] else slug(base.get("match_name") or theme) + ("" if kind == "box" else "_" + kind)
    tid = f"{store}_{suffix}"
    taken = {t["id"] for t in targets}
    n = 2
    while tid in taken:
        tid = f"{store}_{suffix}_{n}"
        n += 1
    t = {"id": tid, "url": url.strip(), "match_name": base.get("match_name", ""), "kind": kind}
    if line_of(key) > 1:
        t["line"] = line_of(key)
    if base.get("aliases"):
        t["aliases"] = list(base["aliases"])
    t["tier"] = base.get("tier", "extra") if sib else "extra"
    t.update(STORE_DEFAULTS.get(store, GENERIC_STORE))
    t["active"] = True
    if found_by:
        t["found_by"] = found_by
    if extra and here:
        t["extra_link"] = True
    cap = base.get("max_price")
    if cap is not None:
        t["max_price"] = cap
    if store == "bestbuy":
        bb_note(url)
        bb_fill([t])
    return t


def add_product(name, kind, cap):
    name = (name or "").strip()
    if not name or kind not in {k for k, _ in kind_options()}:
        return None
    kind = products.kind_of({"match_name": name, "kind": kind})      # 'X Play Booster Box' filed under Collector Booster Box is its own product
    if kind not in {k for k, _ in kind_options()}:
        return None
    theme = products.theme_of({"match_name": name, "kind": kind})
    if not theme:
        return None
    key = f"{theme}|{kind}"
    with LOCK:
        if any(e["key"] == key for e in UI["extra_products"]):
            return key
        UI["extra_products"].append({"key": key, "match_name": name, "kind": kind, "max_price": cap})
    save_ui()
    return key


def remove_product(targets, key):
    gone = [t["id"] for t in targets if key_of(t) == key]
    with LOCK:
        UI["extra_products"] = [e for e in UI["extra_products"] if e["key"] != key]
        UI["products_off"].discard(key)
        for d in ("fav", "setto"):
            (UI.get(d) or {}).pop(key, None)
        for i in gone:
            UI["cells_off"].discard(i)
    save_ui()
    return gone


def add_store(name):
    key = re.sub(r"[^a-z0-9]", "", (name or "").lower())      # same as the store name taken from a web address (samsclub.com -> samsclub)
    if not key:
        return None
    with LOCK:
        if key not in UI["extra_stores"] and key not in STORE_ORDER:
            UI["extra_stores"].append(key)
        STORE_NAMES.setdefault(key, (name or "").strip())
    save_ui()
    return key


def remove_store(targets, store):
    gone = [t["id"] for t in targets if store_of(t) == store]
    with LOCK:
        UI["extra_stores"] = [s for s in UI["extra_stores"] if s != store]
        UI["store_alias"] = {k: v for k, v in UI.get("store_alias", {}).items() if v != store}
        UI["stores_off"].discard(store)
        for i in gone:
            UI["cells_off"].discard(i)
    save_ui()
    return gone


# ------------------------------------------------------------------ MSRP, dismissed reminders, searches, upgrades of older rows

def set_dismissed(tracker_id, on):
    with LOCK:
        d = [x for x in UI["push_dismissed"] if x != tracker_id]
        if on:
            d.append(tracker_id)
        UI["push_dismissed"] = d
    save_ui()


def mark_searched(key, store, found, at=None):
    import time as _t
    with LOCK:
        UI["searched"].setdefault(key, {})[store] = {"found": bool(found), "at": int(at or _t.time())}
    save_ui()
    bump()


def link_norm(url):
    """v75: a link without its ?query / #part and trailing slash, lower case - to recognise a link you marked wrong."""
    return str(url or "").split("#")[0].split("?")[0].rstrip("/").lower()


def add_bad_link(key, store, url):
    """v75: you marked this link as the WRONG product - the search never puts it back for this product."""
    with LOCK:
        lst = UI.setdefault("bad_links", {}).setdefault(key, {}).setdefault(store, [])
        n = link_norm(url)
        if n and n not in lst:
            lst.append(n)
            del lst[:-20]
        UI["searched"].get(key, {}).pop(store, None)
    save_ui()


def bad_links(key):
    with LOCK:
        return sorted({u for v in (UI.get("bad_links") or {}).get(key, {}).values() for u in v})


def unmark_searched(key):
    with LOCK:
        UI["searched"].pop(key, None)
    save_ui()


def _old_theme(name):
    n = products.norm(name)
    return re.sub(r"\s*(collector booster box|collector booster pack|collector booster|gift bundle|secret lair bundle|beam me up bundle|bundle)$", "", n).strip()


def migrate_rows(targets):
    """Older versions put every row you added under 'box', named after the brand ('Magic the Gathering Star Trek Commander Deck') and
    showed it as a Collector Booster Box. This gives such rows their own category (Commander Deck / Play Booster Box) and set name.
    Only rows YOU added are touched. Returns (renames {old key: new key}, number of links changed). Safe to run again."""
    renames, links = {}, 0
    with LOCK:
        for e in UI["extra_products"]:
            name, kind = e.get("match_name", ""), e.get("kind", "box")
            old_key = e["key"]
            nk = kind
            n = products.norm(name)
            if kind == "box" and "collector" not in n:
                if "play booster" in n:
                    nk = "play_booster_box"
                elif "commander" in n:
                    nk = "commander_deck"
            new_key = f"{products.theme_of({'match_name': name, 'kind': nk})}|{nk}"
            if new_key.startswith("|"):
                continue
            if nk != kind:
                e["kind"] = nk
            if new_key != old_key:
                e["key"] = new_key
                renames[old_key] = new_key
                # the links of that row (they still carry the old kind)
                for t in targets:
                    if f"{_old_theme(t.get('match_name', ''))}|{(t.get('kind') or 'box')}" == old_key:
                        t["kind"] = nk
                        links += 1
        seen_keys, kept = set(), []
        for e in UI["extra_products"]:           # two entries that now mean the same row (the one you re-added) become one
            if e.get("key") in seen_keys:
                continue
            seen_keys.add(e.get("key"))
            kept.append(e)
        UI["extra_products"] = kept
        if renames:
            UI["products_off"] = {renames.get(k, k) for k in UI["products_off"]}
            UI["searched"] = {renames.get(k, k): v for k, v in UI["searched"].items()}
            UI["msrp"] = {renames.get(k, k): v for k, v in UI["msrp"].items()}
        _KEY_CACHE.clear()
    if renames:
        save_ui()
    return renames, links


# ---- v167 (owner 2026-12-02/03): WARNINGS. "the little warning icon should appear on the product line with a brief explanation of the
# issue to be cleared manually by the user. Additionally, we should have a warning icon displayed somewhere in the top banner which can
# be clicked and list the current warnings to be cleared (and ideally clicking them would take the user directly to the specific issue)".
# Kept warnings (warnings.json; cleared only by you): a link that was replaced, a cap that was lowered or Buy that was switched off when
# two lists were merged, a product that came back at a first link. Standing warnings (they end by themselves when the cause ends, and
# cannot be cleared): a product that waits for a price cap.
WARN_FILE = "warnings.json"
WARN_KEEP = 200
_warn = {"d": None}
_warn_lock = threading.Lock()


def _warn_load():
    if _warn["d"] is None:
        try:
            import json
            d = json.load(open(WARN_FILE, encoding="utf-8"))
            _warn["d"] = d if isinstance(d, dict) and isinstance(d.get("items"), list) else {"seq": 0, "items": []}
        except Exception:
            _warn["d"] = {"seq": 0, "items": []}
    return _warn["d"]


def _warn_save():
    import json
    try:
        with open(WARN_FILE + ".tmp", "w", encoding="utf-8") as f:
            json.dump(_warn["d"], f, indent=1)
        os.replace(WARN_FILE + ".tmp", WARN_FILE)
    except Exception:
        pass


def warn_add(kind, key, text, now=None):
    """A kept warning for the product row `key` (kind: replaced | merged | cap | buy | back | other). The same kind and text for the same
    product is kept once. -> its id."""
    import time as _t
    with _warn_lock:
        d = _warn_load()
        for w in d["items"]:
            if w.get("key") == key and w.get("kind") == kind and w.get("text") == str(text)[:300]:
                return w["id"]
        d["seq"] = int(d.get("seq") or 0) + 1
        d["items"].append({"id": "w%d" % d["seq"], "kind": str(kind), "key": str(key), "text": str(text)[:300], "at": float(now or _t.time())})
        del d["items"][:-WARN_KEEP]
        _warn_save()
        wid = "w%d" % d["seq"]
    bump()
    return wid


def warn_clear(wid):
    """You cleared one kept warning (or all of them: wid 'all'). -> how many were cleared."""
    if str(wid).startswith("cap:"):                  # v171: the standing "no price cap" sign of one product
        nocap_sign_clear(str(wid)[4:])
        return 1
    with _warn_lock:
        d = _warn_load()
        n0 = len(d["items"])
        d["items"] = [] if wid == "all" else [w for w in d["items"] if w.get("id") != wid]
        n = n0 - len(d["items"])
        if n:
            _warn_save()
    if n:
        bump()
    return n


def warn_list(targets=None):
    """Every open warning, newest first: [{"id", "kind", "key", "product", "text", "at", "clear"}] - the kept ones (clear: True) and the
    standing ones made from the table itself (a product without a price cap; clear: False - it ends when a cap is typed)."""
    def name(k):                           # the row's name as the table shows it ("The Hobbit" + "Collector Booster Box")
        th, _, kd = str(k or "").partition("|")
        try:
            lab = next((lb for sl, lb in kind_options() if sl == kd), "")
            return (title_of(th) + (" " + lab if lab else "")).strip()
        except Exception:
            return th
    with _warn_lock:
        out = [dict(w, clear=True, product=name(w.get("key"))) for w in _warn_load()["items"]]
    seen = set()
    with LOCK:
        cleared, p_off = set(UI.get("nocap_ok") or ()), set(UI["products_off"])
    for t in targets or []:
        # v171: a product you watch without a price cap carries this sign until you clear it or type a cap (the owner, 2026-12-06)
        if no_cap(t) and t.get("active", True) and store_of(t) not in INDEX_STORES:
            k = key_of(t)
            if k in seen or k in cleared or k in p_off:
                continue
            seen.add(k)
            out.append({"id": "cap:" + k, "kind": "nocap", "key": k, "product": name(k), "at": 0, "clear": True,
                        "text": "No price cap: it is watched and shared with the other Restalkers, but you get no restock message for it "
                                "(only when it is back at or under its MSRP) and it is never bought. Type a price cap, or clear this sign."})
    return sorted(out, key=lambda w: -float(w.get("at") or 0))

