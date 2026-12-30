package com.restalker.mobile.core

/**
 * 1.1.8 (owner, 2026-11-24: "trackers on the phone - this should allow user to add/link additional trackers they might already be using
 * which will report to discord and feed our data"). A tracker the user already has on this phone (a Discord server, a restock app, a
 * channel ...) tells them with a notification. For the apps the user chose, Restalker reads that notification's words and asks one
 * thing only: is this about a product I watch? If so the phone looks at that product at once (and buys it if it is in stock at or
 * under the cap - the same as when the PC or the crowd says "go").
 *
 * What counts as "about a product I watch" - the sure signs first:
 *   1. an Amazon product address or a product number (B0...) in the words that is one of the watched products;
 *   2. else the product's NAME: every identifying word of exactly one watched product is in the alert, and the alert does not name
 *      only other stores (an alert about Walmart or Target is not an Amazon restock).
 * An alert that fits two watched products by name is not guessed at (both are looked at - a look costs one page).
 */
object TrackerMatch {
    private val LINK = Regex("amazon\\.[a-z.]{2,6}/(?:[^\\s/?#]+/)?(?:dp|gp/product|gp/aw/d|gp/offer-listing)/([A-Za-z0-9]{10})", RegexOption.IGNORE_CASE)
    private val ASIN = Regex("(?<![A-Za-z0-9])(B0[0-9A-Z]{8})(?![A-Za-z0-9])")
    private val OTHER = Regex("\\b(walmart|target|best\\s?buy|gamestop|game\\s?stop|tcgplayer|tcg\\s?player|ebay|costco|sam'?s club|barnes|pokemon\\s?center|card\\s?kingdom|star city)\\b", RegexOption.IGNORE_CASE)
    /** 1.1.22: the stores this app can look at itself, as an alert names them. Until 1.1.21 EVERY alert that named one of them was dropped
     *  ("another store's restock") - a rule from the time when the app knew only Amazon. ("target price" / "your target" is no store.) */
    private val OWN = listOf("walmart" to Regex("\\bwalmart\\b", RegexOption.IGNORE_CASE), "bestbuy" to Regex("\\bbest\\s?buy\\b", RegexOption.IGNORE_CASE),
        "gamestop" to Regex("\\bgame\\s?stop\\b", RegexOption.IGNORE_CASE), "target" to Regex("(?<!your )(?<!below )(?<!under )\\btarget\\b(?!\\s+(?:price|of|\\$))", RegexOption.IGNORE_CASE))
    fun storesIn(t: String): Set<String> = OWN.filter { it.second.containsMatchIn(t) }.map { it.first }.toSet()
    private val AMAZON = Regex("\\bamazon\\b|\\bamzn\\b|\\ba\\.co/", RegexOption.IGNORE_CASE)
    /** words too common to tell two products apart (each still has to be there; they just cannot be the ONLY thing that fits) */
    private val COMMON = setOf("collector", "booster", "boosters", "play", "set", "draft", "bundle", "display", "commander", "deck", "decks", "edition", "english", "sealed", "new", "mtg")

    private val KIND = Regex("\\b(box|bundle|display|case|pack|deck|kit|tin)\\b")

    data class Hit(val product: Product, val how: String, /** the alert names Amazon / carries an Amazon address (it may be fed to the data) */ val amazon: Boolean,
        /** 1.1.22: the other stores the alert names - each is looked at itself; Amazon is looked at only when the alert names it or names no store */ val stores: Set<String> = emptySet())

    private fun bare(n: String) = n.replace(Regex("\\([^)]*\\)"), " ")
    fun match(text: String, products: List<Product>): List<Hit> {
        val t = text.take(4000)
        if (t.isBlank() || products.isEmpty()) return emptyList()
        val byAsin = products.associateBy { it.asin.uppercase() }
        val ids = LinkedHashSet<String>()
        LINK.findAll(t).forEach { ids += it.groupValues[1].uppercase() }
        ASIN.findAll(t).forEach { ids += it.groupValues[1] }
        val sure = ids.mapNotNull { byAsin[it] }.distinctBy { it.id }
        if (sure.isNotEmpty()) return sure.map { Hit(it, "its Amazon address / product number", true) }
        if (ids.isNotEmpty()) return emptyList()                  // (it names another Amazon product: not a watched one)
        val amazon = AMAZON.containsMatchIn(t)
        val stores = storesIn(t)
        if (!amazon && stores.isEmpty() && OTHER.containsMatchIn(t.replace(Regex("(?i)\\b(your |below |under )?target( price| of|\\s+\\$)"), " "))) return emptyList()  // (a store this app cannot buy at)
        var words = Tokens.fromTitle(t.replace('\n', ' ')).toSet() + Regex("[a-z0-9']+").findAll(t.lowercase()).map { it.value }.toSet()
        // 1.1.22: since 2027 the play booster box is just "Booster Box" / "Booster Display"; "Display" is a box; "Draft Night" comes with and without "Box"
        if ("booster" in words && words.none { it in setOf("collector", "set", "draft", "jumpstart", "omega", "bundle", "deck") }) words = words + "play"
        if ("display" in words || ("draft" in words && "night" in words)) words = words + "box"
        if ("deck" in words) words = words + "precon"
        val out = ArrayList<Hit>(); val tks = HashMap<String, List<String>>()
        for (p in products) {
            // (the product's identifying words, and what KIND of thing it is - "box" tells a booster box from a single booster)
            val tk = ((p.tokens.ifEmpty { Tokens.fromTitle(Tcg.query(bare(p.name))) }).map { it.lowercase() } + KIND.findAll(bare(p.name).lowercase()).map { it.value }).distinct()
            val own = tk.filter { it !in COMMON }
            if (tk.size < 2 || own.isEmpty()) continue            // (a name too plain to be told by)
            if (tk.all { it in words }) { out += Hit(p, "its name", amazon, stores); tks[p.id] = tk }
        }
        // a longer name that fits wins over a shorter one it contains ("... Collector Booster Box" over "... Collector Booster")
        val best = out.filter { h -> out.none { o -> o !== h && tks[o.product.id]!!.size > tks[h.product.id]!!.size && tks[o.product.id]!!.containsAll(tks[h.product.id]!!) } }
        return best.take(3)
    }

    /** 1.1.9 (trackers are on by default): a notification of an app you did not NAME as a tracker counts only when it reads like a
     *  restock alert - it says so ("in stock", "restock", "available now", "add to cart" ...) or carries an Amazon product address.
     *  A friend's message that only mentions a product's name does not. */
    private val ALERT = Regex("\\b(in[ -]?stock|re-?stock(ed|ing|s)?|available now|now available|back in|add to cart|buy now|drop(ped)? live|live now|is live)\\b|" +
        "amazon\\.[a-z.]{2,6}/(?:[^\\s/?#]+/)?(?:dp|gp/product|gp/aw/d|gp/offer-listing)/|\\ba\\.co/", RegexOption.IGNORE_CASE)
    fun looksLikeAlert(text: String): Boolean = ALERT.containsMatchIn(text.take(4000))

    /** 1.1.21: a post of Restalker itself (its Discord server, a restock it told already): not a tracker's news - it would go round in circles. */
    fun ownEcho(pkg: String, text: String): Boolean = pkg.contains("discord") && text.contains("restalker", ignoreCase = true)

    /** The tracker's name as it is shared: letters, digits and a few signs only; never anything of the alert's text. */
    fun cleanName(label: String): String = label.replace(Regex("[^A-Za-z0-9 ._+&'-]"), "").trim().take(40)
}

/**
 * 1.1.19 (owner, 2026-12-14: reading every app's notifications "is concerning from a privacy perspective"; "trackalacker isn't the
 * only tracking app on my phone so I still don't know why it's the only one listed"): which apps count as TRACKER APPS - the only
 * apps whose notifications Restalker opens. Three ways in, so that no single list has to be complete:
 *   1. the apps named here (their package names as the phone reports them / as Google Play lists them);
 *   2. any app whose own NAME or package says it is a restock tracker (only its name is looked at for that - never a notification);
 *   3. any app you add yourself in Settings.
 * Every one has a switch. Pure: CoreTests.
 */
object TrackerApps {
    val BUILT_IN: List<Pair<String, String>> = listOf("com.trackalacker.app" to "TrackaLacker", "com.pricklyfish.hotstock" to "HotStock")
    /** 1.1.21: apps with tracker alerts AND private talk: offered with the switch off. */
    val OFFERED: List<Pair<String, String>> = listOf("com.discord" to "Discord")
    /** 1.1.20: ... and the ones the central settings name (a tracker app can be added for everyone without a new version). */
    val ALL: List<Pair<String, String>> get() = (BUILT_IN + Central.trackerApps()).distinctBy { it.first }
    private fun more(t: String): Boolean = Central.trackerWords().any { t.lowercase().contains(it) }
    private val WORDS = Regex("re-?stock|in-?stock|trackalacker|hotstock|\\btypa\\b|pokewatcher|inventory ?bot|nowinstock", RegexOption.IGNORE_CASE)
    /** [pkg] is a tracker app by its package name alone. */
    fun known(pkg: String): Boolean = ALL.any { it.first == pkg } || ((WORDS.containsMatchIn(pkg) || more(pkg)) && !pkg.startsWith("com.restalker"))
    /** ... or by the name the phone shows for it. */
    fun byName(label: String): Boolean = WORDS.containsMatchIn(label) || more(label)
}
