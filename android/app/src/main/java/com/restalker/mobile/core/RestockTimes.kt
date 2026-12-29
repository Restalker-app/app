package com.restalker.mobile.core

/** 1.1.21 (the owner, 2026-12-28: "how to increase speeds (proactive detection especially)"): when things restock. Every restock this
 *  phone saw or was told of is kept with its time (the last 35 days); from them the likely HOURS are learnt - the same rule as the PC's
 *  (predict.py): the best window of 5 hours in the older half must hold at least 1.5 times its even share of the newer half, else it is
 *  not used. A linked PC sends its own window (it sees more restocks); that one goes first. In the likely hours a product set to Buy
 *  that restocked lately gets its look twice as often. */
class RestockTimes(private val read: () -> String?, private val write: (String) -> Unit, private val zone: () -> java.util.TimeZone = { java.util.TimeZone.getDefault() }) {
    private val times = LinkedHashMap<String, ArrayList<Long>>()
    private var pc: Triple<Double, Double, Long>? = null           // (start hour UTC, how many hours, when heard)
    private var learnt: Pair<Double?, Long> = null to 0L           // (start hour here or null = not clear, when worked out)
    var learntWhy = ""; private set
    // does Amazon's own offer keep its number from one restock to the next? nobody knows it yet: a short mark of it is kept per restock
    private val marks = LinkedHashMap<String, ArrayList<Pair<Long, String>>>()
    init {
        try { MiniJson.obj(read() ?: "")?.let { m ->
            m["t"].asMap()?.forEach { (a, v) -> times[a] = ArrayList(v.asList().mapNotNull { it.asLong() }.map { it * 1000 }) }
            m["o"].asMap()?.forEach { (a, v) -> marks[a] = ArrayList(v.asList().mapNotNull { x -> val l = x.asList(); val t = l.getOrNull(0).asLong(); val k = l.getOrNull(1).asStr(); if (t != null && k != null) t * 1000 to k else null }) }
            m["pc"].asList().let { l -> if (l.size == 3) pc = Triple(l[0].asDouble() ?: 0.0, l[1].asDouble() ?: 0.0, (l[2].asLong() ?: 0L) * 1000) } } } catch (e: Exception) { }
    }
    private fun save() = try { write(MiniJson.write(linkedMapOf("t" to times.mapValues { e -> e.value.map { it / 1000 } }, "pc" to pc?.let { listOf(it.first, it.second, it.third / 1000) }, "o" to marks.mapValues { e -> e.value.map { listOf(it.first / 1000, it.second) } }))) } catch (e: Exception) { }

    @Synchronized fun note(asin: String, now: Long) {
        val l = times.getOrPut(asin) { ArrayList() }
        if (l.isNotEmpty() && now - l.last() < SAME_MS) return
        l.add(now)
        times.values.forEach { it.removeAll { t -> now - t > KEEP_MS } }; times.values.removeAll { it.isEmpty() }
        while (l.size > 150) l.removeAt(0)
        learnt = null to 0L; save()
    }
    @Synchronized fun offer(asin: String, oid: String, now: Long) {
        val m = try { java.security.MessageDigest.getInstance("SHA-256").digest(java.net.URLDecoder.decode(oid.replace("+", "%2B"), "UTF-8").toByteArray()).take(4).joinToString("") { "%02x".format(it) } } catch (e: Exception) { return }
        val l = marks.getOrPut(asin) { ArrayList() }
        if (l.isNotEmpty() && l.last().second == m && now - l.last().first < 30 * 60_000L) return
        l.add(now to m); while (l.size > 12) l.removeAt(0); save()
    }
    @Synchronized fun fromPc(startUtc: Double?, len: Double?, now: Long) {
        val n = if (startUtc == null || len == null || startUtc !in 0.0..24.0 || len !in 1.0..12.0) null else Triple(startUtc, len, now)
        if (n == null && pc == null || n != null && pc != null && n.first == pc!!.first && n.second == pc!!.second && now - pc!!.third < 6 * 3_600_000L) return
        pc = n; save()
    }
    @Synchronized fun recent(asin: String, now: Long, ms: Long = 14 * 86_400_000L): Boolean = times[asin]?.lastOrNull()?.let { now - it <= ms } ?: false
    private fun hour(t: Long): Double { val c = java.util.Calendar.getInstance(zone()); c.timeInMillis = t; return c.get(java.util.Calendar.HOUR_OF_DAY) + c.get(java.util.Calendar.MINUTE) / 60.0 }
    private fun inside(h: Double, s: Double, len: Double) = ((h - s) % 24 + 24) % 24 < len
    private fun best(h: List<Double>): Double = h.maxByOrNull { s -> h.count { inside(it, s, LEN) } } ?: 0.0
    private fun learn(now: Long): Double? {
        if (learnt.second > 0 && now - learnt.second < 6 * 3_600_000L) return learnt.first
        val h = times.values.flatten().sorted().map { hour(it) }
        val r = if (h.size < MIN) { learntWhy = "not enough restocks yet (${h.size} of $MIN)"; null } else {
            val a = h.take(h.size / 2); val b = h.drop(h.size / 2); val s = best(a); val share = b.count { inside(it, s, LEN) }.toDouble() / b.size
            val at = best(h); learntWhy = "%02d:%02d + ${LEN.toInt()} h (${h.size} restocks, ${(share * 100).toInt()} %% of the newer half in it, ${(LEN / 24 * 100).toInt()} %% would be chance)".format(at.toInt(), ((at % 1) * 60).toInt())
            if (share >= LIFT * LEN / 24) at else { learntWhy += " - not clear enough"; null } }
        learnt = r to now
        return r
    }
    /** Is it one of the likely restock hours now? */
    @Synchronized fun likely(now: Long): Boolean {
        pc?.let { p -> if (now - p.third < PC_FRESH_MS) return inside((now % 86_400_000L) / 3_600_000.0, p.first, p.second) }
        return inside(hour(now), learn(now) ?: return false, LEN)
    }
    @Synchronized fun text(name: (String) -> String, now: Long): String {
        val d = java.text.SimpleDateFormat("MM-dd HH:mm", java.util.Locale.US).also { it.timeZone = zone() }
        val own = learn(now)
        return "Restocks of the last 35 days this phone saw or was told of (1.1.21): " + (if (times.isEmpty()) "none" else times.entries.sortedByDescending { it.value.size }.take(12).joinToString("; ") { (a, l) -> "${name(a)} ${l.size}x (${l.takeLast(40).joinToString(", ") { d.format(java.util.Date(it)) }})" }) +
            "\nAmazon's own offer number at each restock (a short mark): " + (if (marks.isEmpty()) "none read yet" else marks.entries.joinToString("; ") { (a, l) -> name(a) + " " + l.joinToString(", ") { d.format(java.util.Date(it.first)) + " " + it.second } }) +
            "\nLikely hours: " + (pc?.let { "your PC's: from %.1f UTC for %.1f h; ".format(it.first, it.second) } ?: "") + "own: " + (if (own == null && learntWhy.isEmpty()) "-" else learntWhy) + (if (likely(now)) " - NOW" else "")
    }
    companion object { const val LEN = 5.0; const val MIN = 24; const val LIFT = 1.5; const val SAME_MS = 10 * 60_000L; const val KEEP_MS = 35 * 86_400_000L; const val PC_FRESH_MS = 14 * 86_400_000L; const val FILE = "restock_times.json" }
}
