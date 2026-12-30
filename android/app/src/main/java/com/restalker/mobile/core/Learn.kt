package com.restalker.mobile.core

/** 1.1.22 (the owner, 2026-12-29: "I would prefer a self healing method rather than a hard coded number ... can this be variable and self
 *  adjust when the program receives feedback from the store pages?"): how long this device stays away from a store that refused it. Every
 *  first try after a pause says "too short" or "long enough"; the next pause lies between the two and closes in on the shortest that works.
 *  When the store changes its rule, its answers say so and the pause follows. The same rule as the PC's (learn.py). Pure: CoreTests. */
class Learn(private val store: Store?) {
    private class R(var short: Double, var enough: Double, var at: Long, var n: Int)
    private val r = HashMap<String, R>()
    init { try { MiniJson.obj(store?.readFile(FILE))?.forEach { (k, v) -> val m = v.asMap() ?: return@forEach; r[k] = R(m["s"].asDouble() ?: 0.0, m["e"].asDouble() ?: 0.0, m["at"].asLong() ?: 0L, (m["n"].asLong() ?: 0L).toInt()) } } catch (e: Exception) { } }
    private fun of(what: String, now: Long): R { val x = r[what]; return if (x == null || now - x.at > OLD_MS) R(0.0, 0.0, now, 0).also { r[what] = it } else x }

    /** How long to stay away now; [start] is only where the learning begins. */
    @Synchronized fun rest(what: String, start: Long, now: Long): Long {
        val x = of(what, now); val s = x.short; val e = x.enough
        val v = if (e > 0 && s > 0) (if (e / s < 1.6) e else Math.sqrt(s * e)) else if (e > 0) e * .7 else if (s > 0) maxOf(s * 1.6, if (s < start) start.toDouble() else 0.0) else start.toDouble()
        return v.coerceIn(LOW_MS.toDouble(), HIGH_MS.toDouble()).toLong()
    }
    /** The first try after a pause of [waited]: was this device let in again? */
    @Synchronized fun tried(what: String, waited: Long, letIn: Boolean, now: Long) {
        if (waited <= 0) return
        val x = of(what, now); val w = waited.toDouble()
        if (letIn) {
            val shorter = x.enough > 0 && w < x.enough * .97
            x.enough = if (x.enough <= 0) w else minOf(x.enough, w)
            x.short = if (x.short >= w || shorter) minOf(x.short, w) * .5 else x.short * .95
        } else {
            x.short = maxOf(x.short, w)
            if (x.enough > 0 && x.enough <= w * 1.05) x.enough = 0.0
        }
        x.at = now; x.n++
        try { store?.writeFile(FILE, MiniJson.write(r.mapValues { mapOf("s" to it.value.short, "e" to it.value.enough, "at" to it.value.at, "n" to it.value.n) })) } catch (e: Exception) { }
    }
    @Synchronized fun text(now: Long): String = "Pauses learnt from the stores' answers (1.1.22): " + (r.entries.joinToString("; ") { (k, x) -> "$k: next ${rest(k, 1_800_000L, now) / 60_000} min (too short ${(x.short / 60_000).toInt()}, long enough ${if (x.enough > 0) (x.enough / 60_000).toInt().toString() else "?"}, ${x.n} tries)" }.ifBlank { "nothing yet" })
    companion object { const val FILE = "learned.json"; const val LOW_MS = 60_000L; const val HIGH_MS = 6 * 3_600_000L; const val OLD_MS = 14 * 86_400_000L }
}
