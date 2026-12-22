package com.restalker.mobile.core

/** 1.1.21 (the owner, 2026-12-22: "older sets should have less frequent checks"; a recent restock is "hot": "temporary faster checking,
 *  then back to its previous rate"): how this device's looks are shared between the products - the same rule as the PC's (hotness.py). A
 *  set out for less than a year gets its full share, each further year half of that, never under 1/8: every product is always looked
 *  at. A product that restocked at or under its price within the last 24 hours gets the full share again; each new restock begins the
 *  24 hours anew; after them it goes back by itself. Pure: CoreTests. */
object Shares {
    const val HOT_MS = 24 * 3_600_000L
    const val MAX = 8L

    /** How many times LONGER than a new set's the time between two looks at [p] is: 1, 2, 4 or 8. */
    fun factor(p: Product, now: Long): Long {
        if (hot(p, now)) return 1L
        val y = Regex("^(19|20)\\d\\d$").find(p.year.trim())?.value?.toInt() ?: return 1L          // (no release year known: as new)
        // (only the YEAR is known here: a set counts from the middle of its year, as on the PC)
        val c = java.util.Calendar.getInstance(java.util.TimeZone.getTimeZone("UTC")); c.clear(); c.set(y, java.util.Calendar.JULY, 1)
        val years = ((now - c.timeInMillis) / (365.25 * 86_400_000.0)).toInt().coerceAtLeast(0)
        return (1L shl years.coerceAtMost(3)).coerceAtMost(MAX)
    }

    /** Did [p] restock - seen here, by the network or at another store - within the last 24 hours, at a price that counts for you? */
    fun hot(p: Product, now: Long): Boolean {
        fun fresh(t: Long) = t in (now - HOT_MS)..(now + 600_000L) && t > 0
        val lim = if (p.cap > 0) p.cap else p.alertCap
        fun fits(pr: Double?) = pr == null || lim <= 0 || pr <= lim + 0.005
        if (fresh(p.episodeStart)) return true
        if (fresh(p.nAt) && p.nPr != null && fits(p.nPr)) return true
        if (p.dSt == "in" && fresh(p.dAt)) return true
        return p.others.any { (it["st"] as? String) == "in" && fresh((it["at"] as? Number)?.toLong() ?: 0L) && fits((it["pr"] as? Number)?.toDouble()) }
    }
}
