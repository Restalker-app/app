package com.restalker.mobile.core

/** 1.1.21 (the owner, 2026-12-28: "all authorized devices check out simultaneously"; "duplicates ... then checkout must continue
 *  successfully"; "why wait 2 seconds"): your PC's browsers and your phones / tablets share ONE cart at a store (Best Buy, Walmart,
 *  Target, GameStop - at Amazon every device has its own Buy now). What each of them does with it is told to the others the moment it
 *  happens: nobody waits for a length of time, nobody takes the product out from under another one, and up to one piece per device
 *  that buys is ordered as it is. The PC's side of the same: multibuy.py, NEWS. */
object CartNews {
    class N(val t: Long, val what: String, val store: String, val who: String, val n: Int, val a: String)
    private val news = ArrayList<N>()
    private val inCo = HashMap<Pair<String, String>, Long>()                          // (store, device) -> until when it counts as checking out there
    val WORDS = setOf("adding", "added", "gone", "pressed", "ordered", "refused", "end")
    const val ME = "me"
    private const val ADDING_MS = 12_000L; private const val ADDED_MS = 120_000L; private const val CO_MS = 90_000L

    /** Said by this device ([ME]) or heard from another one. */
    @Synchronized fun put(what: String, store: String, who: String, n: Int, a: String, now: Long) {
        if (what !in WORDS || Stores.byKey(store) == null) return
        if (what in setOf("ordered", "refused", "end")) inCo.remove(store to who) else inCo[store to who] = now + CO_MS
        // 1.1.22: its checkout is over: an "adding" of its own no longer counts - the store may have refused it (the PC says the same since v177)
        if (what == "end" || what == "refused") news.removeAll { it.what == "adding" && it.store == store && it.who == who && it.a == a }
        if (what != "end") { news.add(N(now, what, store, who, n.coerceIn(1, 9), a)); while (news.size > 200) news.removeAt(0) }
    }
    private fun of(store: String, a: String, since: Long) = news.filter { it.store == store && it.a == a && it.t >= since && it.who != ME }

    /** Another of your devices has it in the cart (or is adding it this moment). */
    @Synchronized fun inCart(store: String, a: String, since: Long, now: Long): Boolean {
        val m = of(store, a, since).lastOrNull { it.what in setOf("adding", "added", "gone", "ordered") } ?: return false
        return (m.what == "added" && now - m.t < ADDED_MS) || (m.what == "adding" && now - m.t < ADDING_MS)
    }
    /** Another of your devices ordered from this cart. */
    @Synchronized fun ordered(store: String, a: String, since: Long): Boolean = of(store, a, since).any { it.what == "ordered" }
    /** Another of your devices is checking out at this store now: nothing is taken out of the cart. */
    @Synchronized fun others(store: String, now: Long): Boolean = inCo.any { it.key.first == store && it.key.second != ME && it.value > now }
    /** Pieces the others have ordered, and pieces they have just pressed Place order for (no answer yet). */
    @Synchronized fun pieces(store: String, a: String, since: Long, now: Long): Pair<Int, Int> {
        val m = of(store, a, since)
        val open = m.filter { p -> p.what == "pressed" && now - p.t < 30_000 && m.none { it.who == p.who && it.t >= p.t && it.what in setOf("ordered", "refused") } }
        return m.filter { it.what == "ordered" }.sumOf { it.n } to open.sumOf { it.n }
    }
    @Synchronized fun clear() { news.clear(); inCo.clear() }
    @Synchronized fun text(): String = if (news.isEmpty()) "none" else news.takeLast(12).joinToString("; ") { "${java.text.SimpleDateFormat("HH:mm:ss", java.util.Locale.US).format(java.util.Date(it.t))} ${it.store} ${it.what}${if (it.n > 1) " x${it.n}" else ""} (${if (it.who == ME) "here" else it.who})" }
}
