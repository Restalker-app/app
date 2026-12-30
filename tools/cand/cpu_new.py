"""Measures how much of the PC this program (and the browsers it started) uses,
so it can be checked from the diagnostics instead of guessed. Needs 'psutil';
without it only the program's own part is measured."""
import os
import threading
import time

VERSION = "v176"

_STATE = {"samples": [], "mode": "starting", "cores": 1, "started": time.time(), "stores": {},
          "pc": [], "mine_mb": [], "mine_by_store": {}, "others": []}
_LOCK = threading.Lock()


def recent_avg(minutes=5):
    """Average of this program's CPU (% of one core) over the last few minute-samples; 0 when there are none yet."""
    with _LOCK:
        s = [x[0] for x in _STATE["samples"][-int(minutes):]]
    return (sum(s) / len(s)) if len(s) >= 3 else 0.0


def pc_busy_avg(minutes=3):
    """Average busy % of the WHOLE PC (all programs, all cores) over the last few minute-samples; None when not measured yet."""
    with _LOCK:
        s = [x[0] for x in _STATE["pc"][-int(minutes):]]
    return (sum(s) / len(s)) if len(s) >= 2 else None


def ram_gb():
    """Total memory of the PC in GB (None until the first look)."""
    with _LOCK:
        return _STATE.get("ram_gb")


def mine_gb(minutes=2):
    """v46: this program's memory (python + all its browsers) in GB, the highest of the last few minute-samples; None when not measured yet."""
    with _LOCK:
        s = [x[0] for x in _STATE["mine_mb"][-int(minutes):]]
    return (max(s) / 1024.0) if len(s) >= 2 else None


def pc_free_gb(minutes=2):
    """The LOWEST free memory (GB, whole PC) over the last few minute-samples; None when not measured yet."""
    with _LOCK:
        s = [x[2] for x in _STATE["pc"][-int(minutes):] if len(x) > 2]
    return min(s) if len(s) >= 2 else None


# ---- stay out of the way of a game: the browsers run at the LOWEST priority, so the PC always serves the game first ----
_PRIO = {"set": 0, "last": "", "errors": 0}


READER_PARTS = ("amazon", "bestbuy", "target", "walmart", "gamestop", "reader")      # the browsers that READ the stores (the others are fixed costs)


def parts_now(max_age=180.0):
    """v80: -> {"cpu": {part: % of one core}, "mb": {part: MB}, "py": % of one core} from the last minute-sample, or None when too old.
    Parts are the --rk-store marks: buyer, reader, the store names, other (the other buying browsers), alerts, pages, finder."""
    with _LOCK:
        c, m = _STATE.get("last_cpu"), _STATE.get("last_mb")
    now = time.time()
    if not c or not m or now - c["at"] > max_age or now - m["at"] > max_age:
        return None
    return {"cpu": dict(c["cpu"]), "mb": dict(m["mb"]), "py": c.get("py") or 0.0}


def part_mb(part):
    p = parts_now()
    return None if p is None else float(p["mb"].get(part, 0.0))


def _eco_mode(pid, on=True):
    """Windows 'efficiency mode' (runs the process on the PC's slow, low-power cores). Only used in Gaming mode."""
    if os.name != "nt":
        return False
    try:
        import ctypes
        from ctypes import wintypes
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x0200, False, int(pid))          # PROCESS_SET_INFORMATION
        if not h:
            return False

        class _PPT(ctypes.Structure):
            _fields_ = [("Version", wintypes.ULONG), ("ControlMask", wintypes.ULONG), ("StateMask", wintypes.ULONG)]
        st = _PPT(1, 1, 1 if on else 0)                     # execution-speed throttling on / off
        ok = k.SetProcessInformation(h, 4, ctypes.byref(st), ctypes.sizeof(st))   # 4 = ProcessPowerThrottling
        k.CloseHandle(h)
        return bool(ok)
    except Exception:
        return False


def game_cores(n):
    """v110: the logical processors this program and its browsers keep to while a game runs: the upper half (on a Ryzen 9 with two
    core groups that is the second group, with its own cache - the game keeps the first group and its cache to itself). None on a
    PC with fewer than 8 logical processors (too few to split)."""
    try:
        n = int(n or 0)
    except Exception:
        return None
    return list(range(n // 2, n)) if n >= 8 else None


_ECO = set()          # pids put in efficiency mode (switched back off when Gaming mode ends)
_AFF = set()          # pids kept to the game-time cores (given every core back when Gaming mode ends)


_MARK = {}            # pid -> its --rk-store mark ("" = none), read once


def buying_pids(kids):
    """v177: the processes of the browsers that BUY (marks "buyer" and "buy-..."), and everything those started."""
    par, own = {}, set()
    for k in kids:
        try:
            ct = k.create_time()                          # (a process number is used again: the start time tells)
            if _MARK.get(k.pid, (0, ""))[0] != ct:
                cl = k.cmdline()
                _MARK[k.pid] = (ct, next((a.split("=", 1)[1] for a in cl if a.startswith("--rk-store=")), "") or next(
                    ("buy-ff" for a in cl if "buyer_profile_" in a), ""))           # (Firefox and Camoufox carry no mark: told by their folder)
            par[k.pid] = k.ppid()
            if _MARK[k.pid][1] == "buyer" or _MARK[k.pid][1].startswith("buy-"):
                own.add(k.pid)
        except Exception:
            _MARK.pop(k.pid, None)
    for _ in range(8):
        more = {p for p, q in par.items() if q in own} - own
        if not more:
            break
        own |= more
    for p in [p for p in _MARK if p not in par]:
        _MARK.pop(p, None)
    return own


def apply_priorities(psutil, me, gaming=False, kids=None, cores=None):
    """Puts every browser process this program started (and, in Gaming mode, the program itself) at the lowest priority.
    Chrome sets its own priorities now and then, so this is repeated (cheap: only processes that differ are touched).
    v110: in Gaming mode they also keep to half of the processors (game_cores) and leave the other half - and its cache - to the
    game; when Gaming mode ends they get every processor back and efficiency mode is switched off again."""
    low = getattr(psutil, "IDLE_PRIORITY_CLASS", None) if os.name == "nt" else 10
    below = getattr(psutil, "BELOW_NORMAL_PRIORITY_CLASS", None) if os.name == "nt" else 5
    n = 0
    try:
        kids = kids if kids is not None else me.children(recursive=True)
    except Exception:
        kids = []
    try:
        cores = cores or psutil.cpu_count() or 1
    except Exception:
        cores = 1
    gc_ = game_cores(cores) if gaming else None
    # v177: a buying browser keeps Windows' normal priority (while you play a game it is as low as the rest, as you wished in November)
    buying = set() if gaming else buying_pids(kids)
    normal = getattr(psutil, "NORMAL_PRIORITY_CLASS", None) if os.name == "nt" else 0
    every = list(range(int(cores)))
    alive = set()
    for k in list(kids) + [me]:
        pid = k.pid
        alive.add(pid)
        try:
            want_ = normal if pid in buying else low
            if k is not me and want_ is not None and k.nice() != want_:
                k.nice(want_)
                n += 1
            if os.name == "nt" and k is not me:
                if gaming:                                   # (again every round: Chrome sets its own now and then)
                    if _eco_mode(pid, True):
                        _ECO.add(pid)
                elif not gaming and pid in _ECO:
                    _eco_mode(pid, False)
                    _ECO.discard(pid)
            if gc_ and hasattr(k, "cpu_affinity"):
                if sorted(k.cpu_affinity()) != gc_:
                    k.cpu_affinity(gc_)
                _AFF.add(pid)
            elif pid in _AFF and hasattr(k, "cpu_affinity"):
                if len(k.cpu_affinity()) != len(every):
                    k.cpu_affinity(every)
                _AFF.discard(pid)
        except Exception:
            _PRIO["errors"] += 1
    _ECO.intersection_update(alive)
    _AFF.intersection_update(alive)
    try:
        want = low if gaming else below
        if want is not None and os.name == "nt" and me.nice() != want:
            me.nice(want)
            n += 1
    except Exception:
        _PRIO["errors"] += 1
    _PRIO["set"] += n
    _PRIO["last"] = (f"{len(kids)} browser processes at lowest priority" + (" + efficiency mode (Gaming mode)" if gaming else "")
                     + (f"; while the game runs this program keeps to processors {gc_[0]}-{gc_[-1]} of {cores} (the game has the others and their cache)"
                        if gc_ else ""))
    return n


# ---- v110: how much of the graphics card each program uses (owner 2026-11-08: "the program is still really lagging when i am playing a
# game" - diagnostics 88: Gaming mode was on, the program at the lowest priority, yet the game lagged; the browsers draw their pages on
# the same graphics card as the game and OBS, and that was never measured). Windows' own count (the one Task Manager shows), read with
# its built-in typeperf tool every 5 minutes, without a window, at the lowest priority. Read only.
GPU_EVERY = 300.0
_GPU = []             # [(t, ours %, {program: %})] newest last


def parse_gpu_csv(text):
    """typeperf's answer -> {pid: % of the graphics card} (per program: its busiest kind of GPU work, as Task Manager shows it)."""
    import csv
    import io
    import re
    rows = [r for r in csv.reader(io.StringIO(text or "")) if r]
    head = next((r for r in rows if "GPU Engine(" in "".join(r)), None)
    if not head:
        return {}
    i = rows.index(head)
    data = next((r for r in rows[i + 1:] if len(r) == len(head)), None)
    if not data:
        return {}
    per = {}
    for h, v in zip(head[1:], data[1:]):
        m = re.search(r"pid_(\d+)_.*?engtype_([^)\\]*)\)", h)
        if not m:
            continue
        try:
            x = float(str(v).strip() or 0)
        except Exception:
            continue
        d = per.setdefault(int(m.group(1)), {})
        d[m.group(2)] = d.get(m.group(2), 0.0) + x
    return {pid: min(100.0, max(d.values())) for pid, d in per.items() if d}


def _gpu_look(psutil, me):
    import subprocess
    r = subprocess.run(["typeperf", r"\GPU Engine(*)\Utilization Percentage", "-sc", "1"], capture_output=True, text=True, timeout=40,
                       creationflags=(0x08000000 | 0x00000040) if os.name == "nt" else 0)      # no window, lowest priority
    by_pid = parse_gpu_csv(r.stdout)
    if not by_pid:
        return None
    try:
        mine = {me.pid} | {k.pid for k in me.children(recursive=True)}
    except Exception:
        mine = {me.pid}
    ours, others = 0.0, {}
    for pid, x in by_pid.items():
        if pid in mine:
            ours += x
            continue
        if x < 0.5:
            continue
        try:
            nm = psutil.Process(pid).name()
        except Exception:
            nm = f"pid {pid}"
        others[nm] = others.get(nm, 0.0) + x
    snap = (time.time(), min(100.0, ours), others)
    with _LOCK:
        _GPU.append(snap)
        del _GPU[:-24]
    return snap


def gpu_text():
    with _LOCK:
        g = list(_GPU)
    if not g:
        return " GPU: not measured yet (Windows only, every 5 minutes)." if os.name == "nt" else ""
    last = g[-6:]
    avg = sum(x[1] for x in last) / len(last)
    tot = {}
    for _t, _o, oth in last:
        for k, v in oth.items():
            tot[k] = tot.get(k, 0.0) + v / len(last)
    top = sorted(tot.items(), key=lambda kv: -kv[1])[:5]
    return (f" GRAPHICS CARD (Windows' own count, every 5 min, last 30 min average, % of the card): this program's browsers {avg:.0f}% "
            f"(latest {g[-1][1]:.0f}%, highest {max(x[1] for x in g):.0f}%); other programs: "
            + (", ".join(f"{k} {v:.0f}%" for k, v in top) or "none above 1%") + ".")


def priority_text():
    return _PRIO["last"] or "not applied yet"


def summary():
    """One short text for the diagnostics."""
    with _LOCK:
        s = list(_STATE["samples"])
        mode, cores = _STATE["mode"], _STATE["cores"]
    if not s:
        return f"no samples yet ({mode})"
    tot = [x[0] for x in s]
    py = [x[1] for x in s]
    br = [x[2] for x in s]
    avg = sum(tot) / len(tot)
    with _LOCK:
        st = {k: list(v) for k, v in _STATE["stores"].items()}
    per = ""
    if st:
        # average over the last 30 minutes, per store (which store's browser costs what)
        parts = sorted(((sum(v[-30:]) / len(v[-30:]), k) for k, v in st.items()), reverse=True)
        per = " Browsers by store (last 30 min, % of one core): " + ", ".join(f"{k} {a:.0f}%" for a, k in parts) + "."
    return (f"{len(s)} samples, 1 per minute ({mode}). This program + its browsers, as % of ONE core: "
            f"average {avg:.0f}%, highest {max(tot):.0f}%, latest {tot[-1]:.0f}%  "
            f"(= average {avg / cores:.1f}% of the whole PC, {cores} cores). "
            f"Of the average: python {sum(py) / len(py):.0f}%, browsers {sum(br) / len(br):.0f}%." + per + _extra_text() + gpu_text())


def _extra_text():
    """Whole-PC load, memory, and which OTHER programs are busy - so 'my PC is slow' can be traced to its cause."""
    try:
        with _LOCK:
            pc = list(_STATE["pc"])
            mine = list(_STATE["mine_mb"])
            by = {k: list(v) for k, v in _STATE["mine_by_store"].items()}
            oth = list(_STATE["others"])
            by_exe = dict(_STATE.get("by_exe") or {})
        if not pc:
            return ""
        cpu = [x[0] for x in pc]
        used = [x[1] for x in pc]
        avail = [x[2] for x in pc]
        out = (f" WHOLE PC (all programs): busy average {sum(cpu) / len(cpu):.0f}%, highest {max(cpu):.0f}%, latest {cpu[-1]:.0f}%; "
               f"memory used latest {used[-1]:.0f}% (highest {max(used):.0f}%), free memory latest {avail[-1]:.1f} GB (lowest {min(avail):.1f} GB).")
        if mine:
            first = mine[:60]
            out += (f" THIS PROGRAM'S MEMORY: now {mine[-1][0]:.0f} MB (python {mine[-1][1]:.0f} MB, browsers {mine[-1][2]:.0f} MB); "
                    f"first hour average {sum(m[0] for m in first) / len(first):.0f} MB; highest {max(m[0] for m in mine):.0f} MB.")
            if by:
                top = sorted(((v[-1], k) for k, v in by.items() if v), reverse=True)
                out += " Browser memory by store now: " + ", ".join(f"{k} {a:.0f} MB" for a, k in top) + "."
            out += " (these are the amounts IN USE at this moment - the housekeeping hands unused pages back every 5 minutes.) " + priv_text()
        if by_exe:
            topx = sorted(by_exe.items(), key=lambda kv: -kv[1][1])[:8]
            out += " This program's processes now ([store] program: count, MB): " + "; ".join(f"{k}: {c}, {m:.0f} MB" for k, (c, m) in topx) + "."
        if oth:
            last30 = oth[-30:]
            cpu_sum, mem_last = {}, {}
            for snap in last30:
                for name, (c, m) in snap.items():
                    cpu_sum[name] = cpu_sum.get(name, 0.0) + c
            for name, (c, m) in last30[-1].items():
                mem_last[name] = m
            topc = sorted(((v / len(last30), k) for k, v in cpu_sum.items()), reverse=True)[:5]
            topm = sorted(((v, k) for k, v in mem_last.items()), reverse=True)[:5]
            out += (" OTHER PROGRAMS busiest (last 30 min average, % of one core): "
                    + (", ".join(f"{k} {a:.0f}%" for a, k in topc if a >= 1) or "none above 1%") + "."
                    + " Using most memory now: " + ", ".join(f"{k} {m:.0f} MB" for m, k in topm) + ".")
        return out
    except Exception as e:
        return f" (whole-PC part failed: {e})"


# ---- v170: what each part of this program has TAKEN from the PC's memory -------------------------------------------------------------
# (the owner's PC, 2026-12-06: 64 GB, free memory 0.8 GB at 23:25 and 0.0 GB from 03:28 on; the alert browser was gone for 23 minutes,
#  Amazon was not read for 18, every store's readers failed; the disk lost 80 GB in 36 hours - Windows' page file growing. None of the
#  program's limits had answered.) Every limit looked at the memory a process has IN USE right now (its "working set") - and the
#  housekeeping hands exactly that back to Windows every 5 minutes. Memory a browser has taken and never touches again (a leak) is
#  never "in use right now": it was invisible to every limit while Windows had to keep it. And only this program's own child
#  processes were counted - a browser whose starter had ended was not.
#  Here: Windows' "private bytes" (what a process has TAKEN - handing pages back does not change it) of every browser that carries
#  this program's mark (--rk-store=...), whoever its parent is, and of everything those browsers started. memguard.py acts on it.
_MARKS = {}        # pid -> (create time, part or None)

# v172 (the owner's PC, 2026-12-09: 32.4 GB taken, 14.9 GB of it under "helpers" - a part the memory limits never start fresh):
# Firefox and Camoufox cannot carry this program's mark on their command line the way Chrome does, so every Firefox-type browser -
# the stores' readers and the two buying browsers - was counted as a "helper", and none of the limits (3 GB a part, 6 hours a
# browser) ever applied to them. They are told apart now:
#   - a browser started through launch_marked() belongs to the part named there (a reader: its store);
#   - a Firefox-type browser whose own folder is one of the buying browsers' (buyer_profile_firefox / _camoufox) is "buy-<kind>".
# From then on they have their own lines in MEMORY TAKEN, and memguard's limits act on them like on every other part.
# v175 (the owner's PC, 2026-12-27: 36 processes "camoucat.exe" with 11-15 GB under "helpers"): the makers of Camoufox renamed their browser,
# the weekly update brought it in, and every limit that went by its NAME stopped seeing it. A Firefox-type browser is now known by what it
# is NOT (whatever its name): a program started by this one that is neither Chrome / Edge nor one of the plain tools below.
_OTHER = ("chrome", "msedge", "chromium", "headless_shell", "chrome-headless-shell", "node", "python", "pythonw", "py", "conhost", "cmd", "powershell", "pwsh", "sh", "bash",
          "wscript", "cscript", "taskkill", "tasklist", "wmic", "crashpad_handler", "chrome_crashpad_handler", "elevation_service", "werfault", "pip", "openconsole", "windowsterminal", "schtasks", "ping", "rundll32", "explorer", "reg", "attrib")


class _FF:
    KNOWN = ("firefox", "camoufox", "camoucat", "firefox-bin", "camoufox-bin", "camoucat-bin")

    def __contains__(self, n):
        n = str(n or "").lower()
        n = n[:-4] if n.endswith(".exe") else n
        return n in self.KNOWN

    @staticmethod
    def plain(n):
        n = str(n or "").lower()
        n = n[:-4] if n.endswith(".exe") else n
        return not n or n in _OTHER or n.startswith("python")


FF_NAMES = _FF()
_FF_MARKS = {}     # pid -> (create time, part): the Firefox-type browsers launch_marked() saw being started
_FF_LAUNCH = threading.Lock()


def _ff_procs(psutil):
    """-> {pid: (create time, parent pid)} of every Firefox-type process on the PC."""
    out = {}
    own = set()
    try:
        own = {c.pid for c in psutil.Process(os.getpid()).children(recursive=True)}
    except Exception:
        pass
    for p in psutil.process_iter(["pid", "ppid", "name", "create_time"]):
        try:
            n = str(p.info.get("name") or "")
            if n.lower() in FF_NAMES or (p.info["pid"] in own and not FF_NAMES.plain(n)):
                out[p.info["pid"]] = (float(p.info.get("create_time") or 0.0), p.info.get("ppid"))
        except Exception:
            continue
    return out


def launch_marked(part, fn, settle=0.4):
    """Runs fn() - the start of ONE Firefox / Camoufox browser - and notes the browser processes it started as belonging to `part`.
    One such start at a time (so a browser is never given to the wrong part). -> what fn returned. Never fails because of the noting."""
    try:
        import psutil
    except Exception:
        return fn()
    with _FF_LAUNCH:
        try:
            before = _ff_procs(psutil)
        except Exception:
            before = None
        r = fn()
        if before is not None and part:
            try:
                time.sleep(settle)
                after = _ff_procs(psutil)
                new = {pid: v for pid, v in after.items() if pid not in before or before[pid][0] != v[0]}
                for pid, (ct, pp) in new.items():
                    if pp not in new:                       # (the browser itself - what it starts is counted with it)
                        _FF_MARKS[pid] = (ct, str(part)[:24])
            except Exception:
                pass
        return r


def ff_part_of(pid, ct, cmdline):
    """The part a Firefox-type process belongs to, or None: noted at its start, or a buying browser by its own folder."""
    m = _FF_MARKS.get(pid)
    if m and abs(m[0] - ct) < 1.0:
        return m[1]
    try:
        for a in cmdline or ():
            a = str(a).replace("\\", "/").rstrip("/")
            for kind in ("firefox", "camoufox"):
                if ("/buyer_profile_" + kind) in a:          # (v174: wherever it stands in the word - it had to be its very end)
                    return "buy-" + kind
    except Exception:
        pass
    return None


def ff_pids(part):
    """The live Firefox-type browsers of one part (memguard: to start it fresh). -> [psutil.Process]"""
    out = []
    try:
        import psutil
        for p in psutil.process_iter(["pid", "name", "create_time", "cmdline"]):
            try:
                if str(p.info.get("name") or "").lower() not in FF_NAMES and p.info["pid"] not in _FF_MARKS and FF_NAMES.plain(p.info.get("name")):
                    continue
                if ff_part_of(p.info["pid"], float(p.info.get("create_time") or 0.0), p.info.get("cmdline")) == part:
                    out.append(p)
            except Exception:
                continue
    except Exception:
        pass
    return out


def ff_kill(part):
    """Ends every Firefox-type browser of one part (and what it started). -> how many browsers were ended."""
    n = 0
    for p in ff_pids(part):
        try:
            for c in p.children(recursive=True):
                try:
                    c.kill()
                except Exception:
                    pass
            p.kill()
            n += 1
        except Exception:
            continue
    return n


def _priv_mb(p):
    mi = p.memory_info()
    v = getattr(mi, "private", None)
    if v is None:
        v = mi.rss              # (not Windows: the nearest there is)
    return v / 1048576.0


def _nm(p):
    try:
        return p.name() or ""
    except Exception:
        return ""


def _helper_kind(p):
    """v174: what an unmarked process of this program is: the automation's own helper programs, a Firefox-type browser, or something else."""
    n = _nm(p).lower()
    return "drivers" if n in ("node.exe", "node") else "helpers" if FF_NAMES.plain(n) else "firefox-type"


def census(psutil, me):
    """One look at every process of the PC -> {"at", "parts": {part: MB taken}, "n": {part: processes}, "py": MB, "total": MB,
    "browsers": {part: main browser processes}, "strays": marked browsers that are not this program's own children}."""
    procs = {}
    for p in psutil.process_iter(["pid", "ppid", "create_time"]):
        try:
            procs[p.info["pid"]] = (p, p.info.get("ppid"), float(p.info.get("create_time") or 0.0))
        except Exception:
            continue
    kids_of = {}
    for pid, (_p, pp, ct) in procs.items():
        # (a parent number can be handed to a new, unrelated program after the real parent ended: a "child" older than its parent is not one)
        if pp in procs and pp != pid and procs[pp][2] <= ct + 1.0:
            kids_of.setdefault(pp, []).append(pid)

    def tree(root):
        seen, todo = set(), [root]
        while todo:
            x = todo.pop()
            if x in seen:
                continue
            seen.add(x)
            todo.extend(kids_of.get(x, ()))
        return seen
    mine = tree(me.pid) if me.pid in procs else {me.pid}
    marked = []
    for pid, (p, _pp, ct) in procs.items():
        if pid == me.pid or pid == 0:
            continue
        m = _MARKS.get(pid)
        if m is None or m[0] != ct:
            part = None
            try:
                cl = p.cmdline()
                for a in cl:
                    if a.startswith("--rk-store="):
                        part = a.split("=", 1)[1][:24] or None
                        break
                if part is None and (pid in _FF_MARKS or not FF_NAMES.plain(p.name())):
                    part = ff_part_of(pid, ct, cl)            # (v172: a Firefox / Camoufox browser - see launch_marked)
            except Exception:
                part = None
            m = (ct, part)
            # v174 (the owner's PC, 2026-12-20: 10 GB under "helpers" - both Firefox-type buying browsers were in it): a Firefox-type
            # browser that could not be told apart yet (it was just starting) is looked at again next time, not written off for good
            if part is not None or time.time() - ct > 900 or FF_NAMES.plain(_nm(p)):
                _MARKS[pid] = m
        if m[1]:
            marked.append((ct, pid, m[1]))
    for pid in list(_MARKS):
        if pid not in procs:
            _MARKS.pop(pid, None)
    for pid in list(_FF_MARKS):
        if pid not in procs or abs(procs[pid][2] - _FF_MARKS[pid][0]) >= 1.0:
            _FF_MARKS.pop(pid, None)
    part_of, browsers, strays, born = {}, {}, 0, {}
    for ct, pid, part in sorted(marked):                  # (the oldest first: a browser owns what it started)
        if pid in part_of:
            continue                                      # (a helper of a browser that carries the mark too)
        browsers[part] = browsers.get(part, 0) + 1
        born[part] = min(born.get(part, ct), ct) if ct else born.get(part, 0.0)      # (v171: since when this part's browser has been open)
        if pid not in mine:
            strays += 1
        for q in tree(pid):
            part_of.setdefault(q, part)
    for pid in mine:
        if pid != me.pid:
            part_of.setdefault(pid, _helper_kind(procs[pid][0]) if pid in procs else "helpers")      # (the automation helpers and what else this program started)
    parts, n = {}, {}
    for pid, part in part_of.items():
        try:
            mb = _priv_mb(procs[pid][0])
        except Exception:
            continue
        parts[part] = parts.get(part, 0.0) + mb
        n[part] = n.get(part, 0) + 1
    try:
        py = _priv_mb(me)
    except Exception:
        py = 0.0
    return {"at": time.time(), "parts": parts, "n": n, "py": py, "total": py + sum(parts.values()), "browsers": browsers, "strays": strays, "born": born}


def priv_now(max_age=180.0):
    """v170: the last census (see census) or None when there is none / it is too old."""
    with _LOCK:
        c = _STATE.get("priv")
    if not c or time.time() - c["at"] > max_age:
        return None
    return {"at": c["at"], "parts": dict(c["parts"]), "n": dict(c["n"]), "py": c["py"], "total": c["total"], "browsers": dict(c["browsers"]), "strays": c["strays"]}


def priv_text():
    """v170: one line for the diagnostics and the report's summary - what each part has taken."""
    with _LOCK:
        c = _STATE.get("priv")
        hist = list(_STATE.get("priv_hist") or [])
    if not c:
        return "MEMORY TAKEN (v170): not measured yet (once a minute)."
    top = sorted(c["parts"].items(), key=lambda kv: -kv[1])
    first = hist[:60]
    return ("MEMORY TAKEN by this program (v170: what each part has taken from the PC - also what it never touches again; the limits go by this, "
            f"see memguard): {c['total'] / 1024.0:.1f} GB now (the program itself {c['py']:.0f} MB); by part: "
            + (", ".join(f"{k} {v / 1024.0:.1f} GB ({c['n'].get(k, 0)} processes)" for k, v in top) or "no browser open")
            + (f"; first hour average {sum(first) / len(first) / 1024.0:.1f} GB, highest {max(hist) / 1024.0:.1f} GB" if hist else "")
            + (f"; browsers found that are not this program's own children: {c['strays']}" if c.get("strays") else "") + ".")


def _whole_pc(psutil, me, kids, owner, others):
    """One look at the whole PC: total load, memory, this program's memory, and the busiest other programs."""
    sys_cpu = psutil.cpu_percent(None)
    vm = psutil.virtual_memory()
    by_exe = {}
    py_mb = 0.0
    try:
        py_mb = me.memory_info().rss / 1048576.0
    except Exception:
        pass
    br_mb, by_store = 0.0, {}
    ours = {me.pid}
    for k in kids:
        ours.add(k.pid)
        try:
            m = k.memory_info().rss / 1048576.0
        except Exception:
            continue
        br_mb += m
        try:
            en = (k.name() or "?").lower()[:30]
        except Exception:
            en = "?"
        key = ("[" + owner.get(k.pid, "other") + "] " + en)
        c0 = by_exe.get(key, (0, 0.0))
        by_exe[key] = (c0[0] + 1, c0[1] + m)
        by_store[owner.get(k.pid, "other")] = by_store.get(owner.get(k.pid, "other"), 0.0) + m
    snap, alive = {}, set()
    for p in psutil.process_iter(["pid", "name"]):
        pid = p.info["pid"]
        alive.add(pid)
        if pid in ours or pid == 0:
            continue
        q = others.setdefault(pid, p)
        try:
            c = q.cpu_percent(None)
            m = q.memory_info().rss / 1048576.0
        except Exception:
            continue
        name = (p.info.get("name") or "?")[:40]
        a = snap.get(name, (0.0, 0.0))
        snap[name] = (a[0] + c, a[1] + m)
    for pid in list(others):
        if pid not in alive:
            others.pop(pid, None)
    keep = dict(sorted(snap.items(), key=lambda kv: -kv[1][0])[:8])
    for name, v in sorted(snap.items(), key=lambda kv: -kv[1][1])[:8]:
        keep[name] = v
    with _LOCK:
        _STATE["ram_gb"] = vm.total / 1073741824.0
        _STATE["by_exe"] = by_exe
        _STATE["pc"].append((sys_cpu, vm.percent, vm.available / 1073741824.0))
        _STATE["pc"] = _STATE["pc"][-720:]
        _STATE["mine_mb"].append((py_mb + br_mb, py_mb, br_mb))
        _STATE["mine_mb"] = _STATE["mine_mb"][-720:]
        for store, v in by_store.items():
            _STATE["mine_by_store"].setdefault(store, []).append(v)
            _STATE["mine_by_store"][store] = _STATE["mine_by_store"][store][-720:]
        _STATE["last_mb"] = {"at": time.time(), "mb": dict(by_store)}          # v80: memory of each part of the program, right now
        _STATE["others"].append(keep)
        _STATE["others"] = _STATE["others"][-720:]


def _tidy_memory():
    """Every 10 minutes: collect garbage and hand unused memory pages back to Windows."""
    try:
        import gc
        gc.collect()
    except Exception:
        pass
    try:
        import ctypes
        ctypes.windll.psapi.EmptyWorkingSet(ctypes.windll.kernel32.GetCurrentProcess())
    except Exception:
        pass


_CENSUS = {"last": None}


def _census(log_fn, me):
    """Every 30 minutes, if this program's python part is big: what kinds of objects it holds (to find a leak)."""
    rss = me.memory_info().rss / 1048576.0
    try:
        rss = max(rss, _priv_mb(me))      # v170: what it has TAKEN (the amount "in use" is handed back every 5 minutes and hid a leak)
    except Exception:
        pass
    if rss < 650:       # v45 (was 500): more products = a bigger normal size
        return
    import gc, sys
    counts, sizes = {}, {}
    for o in gc.get_objects():
        t = type(o).__name__
        counts[t] = counts.get(t, 0) + 1
        if t in ("str", "bytes", "list", "dict", "tuple", "set", "bytearray"):
            try:
                sizes[t] = sizes.get(t, 0) + sys.getsizeof(o)
            except Exception:
                pass
    top = sorted(counts.items(), key=lambda kv: -kv[1])[:6]
    big = sorted(sizes.items(), key=lambda kv: -kv[1])[:5]
    prev = _CENSUS["last"] or {}
    grow = ", ".join(f"{k} {v / 1048576:.0f} MB ({(v - prev.get(k, v)) / 1048576:+.0f})" for k, v in big)
    _CENSUS["last"] = dict(sizes)
    del counts, sizes
    log_fn(f"[memory] python part {rss:.0f} MB. Most numerous objects: " + ", ".join(f"{k} {v}" for k, v in top)
           + f". Biggest by size (change since last look): {grow}.")


def start(log_fn=print, every=60.0):
    def loop():
        try:
            import psutil
        except Exception:
            psutil = None
        if psutil is None:
            _STATE["mode"] = "python part only - run 'py -m pip install psutil' to include the browsers"
            last_cpu, last_t = time.process_time(), time.time()
            while True:
                time.sleep(every)
                now_cpu, now_t = time.process_time(), time.time()
                pct = 100.0 * (now_cpu - last_cpu) / max(0.001, now_t - last_t)
                last_cpu, last_t = now_cpu, now_t
                with _LOCK:
                    _STATE["samples"].append((pct, pct, 0.0))
                    _STATE["samples"] = _STATE["samples"][-720:]
            return
        _STATE["mode"] = "psutil"
        _STATE["cores"] = psutil.cpu_count() or 1
        me = psutil.Process()

        def _sweep():
            while True:
                try:
                    g = False
                    try:
                        import hotness
                        g = hotness.gaming()
                    except Exception:
                        pass
                    apply_priorities(psutil, me, g)
                except Exception:
                    pass
                time.sleep(10.0)
        threading.Thread(target=_sweep, daemon=True, name="priority-sweeper").start()

        def _gpu_loop():
            time.sleep(60.0)
            fails = 0
            while os.name == "nt" and fails < 5:
                try:
                    fails = 0 if _gpu_look(psutil, me) else fails + 1
                except Exception:
                    fails += 1
                time.sleep(GPU_EVERY)
        threading.Thread(target=_gpu_loop, daemon=True, name="gpu-monitor").start()
        known = {}
        tags = {}      # pid -> store name (read from the --rk-store= mark the program puts on its browsers)
        me.cpu_percent(None)
        try:
            psutil.cpu_percent(None)
        except Exception:
            pass
        others = {}        # pid -> Process (kept so cpu_percent can compare with the last look)
        n = 0
        while True:
            time.sleep(every)
            try:
                kids = me.children(recursive=True)
            except Exception:
                kids = []
            py = me.cpu_percent(None)
            br = 0.0
            alive = set()
            use = {}
            for k in kids:
                alive.add(k.pid)
                p = known.setdefault(k.pid, k)
                if k.pid not in tags:
                    tags[k.pid] = None
                    try:
                        for a in p.cmdline():
                            if a.startswith("--rk-store="):
                                tags[k.pid] = a.split("=", 1)[1]
                                break
                    except Exception:
                        pass
                try:
                    use[k.pid] = p.cpu_percent(None)
                except Exception:
                    use[k.pid] = 0.0
                br += use[k.pid]
            # who owns each process: the nearest parent that carries a store mark; helper programs
            # that start a marked browser (the automation driver) are credited to that store
            ppid = {}
            for k in kids:
                try:
                    ppid[k.pid] = k.ppid()
                except Exception:
                    ppid[k.pid] = None
            owner = {}
            for pid in use:
                q, hops = pid, 0
                while q is not None and hops < 8 and tags.get(q) is None:
                    q, hops = ppid.get(q), hops + 1
                if q is not None and tags.get(q):
                    owner[pid] = tags[q]
            for pid, store in list(owner.items()):
                q, hops = ppid.get(pid), 0
                while q in ppid and hops < 3 and q not in owner:
                    owner[q] = store
                    q, hops = ppid.get(q), hops + 1
            by_store = {}
            for pid, v in use.items():
                by_store[owner.get(pid, "other")] = by_store.get(owner.get(pid, "other"), 0.0) + v
            for pid in list(known):
                if pid not in alive:
                    known.pop(pid, None)
                    tags.pop(pid, None)
            try:
                _whole_pc(psutil, me, kids, owner, others)
            except Exception:
                pass
            try:                                           # v170: what each part has TAKEN (see census)
                c = census(psutil, me)
                with _LOCK:
                    _STATE["priv"] = c
                    _STATE.setdefault("priv_hist", []).append(c["total"])
                    _STATE["priv_hist"] = _STATE["priv_hist"][-720:]
            except Exception:
                pass
            with _LOCK:
                _STATE["samples"].append((py + br, py, br))
                _STATE["samples"] = _STATE["samples"][-720:]
                for store, v in by_store.items():
                    _STATE["stores"].setdefault(store, []).append(v)
                    _STATE["stores"][store] = _STATE["stores"][store][-720:]
                _STATE["last_cpu"] = {"at": time.time(), "cpu": dict(by_store), "py": py}
            n += 1
            if n % 10 == 0:
                _tidy_memory()
            if n % 5 == 0:
                log_fn(f"[cpu] {summary()}")
            if n % 30 == 0:
                try:
                    _census(log_fn, me)
                except Exception:
                    pass

    threading.Thread(target=loop, daemon=True, name="cpu-monitor").start()
