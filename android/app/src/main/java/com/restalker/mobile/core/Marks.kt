package com.restalker.mobile.core

/** 1.1.21 (the owner, 2026-12-22): Favorites (the heart) and "Move to set" - what you mark on one device is so on every linked one
 *  (the PC's favorites and sets, v174: the SAME words in the link's posts: "fv": {asin: [1 or 0, when]}, "mv": {asin: [set, when]}, times
 *  in seconds). The newer choice counts. A set only says where the product is SHOWN: its name, its links and what the page must say
 *  stay as they are. "" = back to the set of its own name. Pure: CoreTests. */
object Marks {
    const val MAX_NAME = 60
    fun clean(s: String?): String = (s ?: "").replace(Regex("[\\s\\p{Cntrl}]+"), " ").trim().take(MAX_NAME)

    /** The heart pressed. -> is it a favorite now */
    fun favorite(store: Store, id: String, on: Boolean, now: Long = System.currentTimeMillis()): Boolean {
        store.update(id) { it.copy(fav = on, favAt = maxOf(now, it.favAt + 1)) }
        return on
    }
    /** "Move to set": [name] "" = the set of its own name. -> the set it stands in now */
    fun move(store: Store, id: String, name: String, now: Long = System.currentTimeMillis()): String {
        val p = store.product(id) ?: return ""
        // (kept as chosen, also when it is the set shown now: a linked PC sends that set already moved, so "its own" is not known here)
        val set = clean(name).let { n -> if (n.isEmpty()) "" else sets(store.products()).firstOrNull { it.equals(n, true) } ?: n }
        store.update(id) { it.copy(setTo = set, setAt = maxOf(now, it.setAt + 1), setYear = if (set.isEmpty()) "" else yearOf(store.products(), set, id)) }
        return set.ifEmpty { Groups.own(p).second }
    }
    /** The sets that exist now, by name - what "Move to set" offers. */
    fun sets(products: List<Product>): List<String> = products.map { Groups.of(it).second }.distinctBy { it.lowercase() }.sortedBy { it.lowercase() }
    /** The year a set stands under: that of the products that are in it by themselves (a set you named yourself: none). */
    private fun yearOf(products: List<Product>, set: String, but: String): String =
        products.filter { it.id != but }.map { Groups.own(it) }.firstOrNull { it.second.equals(set, true) }?.first?.takeIf { it != Groups.MINE } ?: ""

    /** For the link's posts. */
    fun post(products: List<Product>): Map<String, Any?> {
        val fv = products.filter { it.favAt > 0 }.associate { it.asin to listOf(if (it.fav) 1 else 0, it.favAt / 1000.0) }
        val mv = products.filter { it.setAt > 0 }.associate { it.asin to listOf(it.setTo, it.setAt / 1000.0) }
        return LinkedHashMap<String, Any?>().also { if (fv.isNotEmpty()) it["fv"] = fv; if (mv.isNotEmpty()) it["mv"] = mv }
    }
    /** What a linked device posted. -> how many changed here */
    fun take(store: Store, msg: Map<String, Any?>, now: Long): Int {
        val fv = msg["fv"].asMap() ?: emptyMap(); val mv = msg["mv"].asMap() ?: emptyMap()
        if (fv.isEmpty() && mv.isEmpty()) return 0
        var n = 0
        for (p in store.products()) {
            when_(fv[p.asin], now)?.let { (v, at) -> if (at > p.favAt) { val on = v == true || (v.asDouble() ?: 0.0) != 0.0; store.update(p.id) { it.copy(fav = on, favAt = at) }; n++ } }
            when_(mv[p.asin], now)?.let { (v, at) -> if (at > p.setAt) {
                val set = clean(v.asStr())
                val y = if (set.isEmpty()) "" else yearOf(store.products(), set, p.id)
                store.update(p.id) { it.copy(setTo = set, setAt = at, setYear = y) }; n++ } }
        }
        return n
    }
    private fun when_(x: Any?, now: Long): Pair<Any?, Long>? {
        val l = x.asList(); if (l.size < 2) return null
        val at = Math.round((l[1].asDouble() ?: return null) * 1000)
        return if (at <= 0 || at > now + 600_000L) null else l[0] to at
    }
}
