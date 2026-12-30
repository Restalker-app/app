package com.restalker.mobile.core

/** 1.1.22: Restock Buddy posts every restock it sees on Bluesky, an open network anyone may read. Only what its posts say is used: product,
 *  store, price, open or gone. The same reader as the PC's (buddy.py). Pure: CoreTests. */
object Buddy {
    const val NAME = "Restock Buddy"
    const val DID = "did:plc:hxxaws6dbygv66k5nqyfuz67"
    const val PAGE = "https://bsky.app/profile/restockbuddy.app"
    val LIVE = listOf("jetstream2.us-east", "jetstream1.us-east", "jetstream2.us-west", "jetstream1.us-west").map { "wss://$it.bsky.network/subscribe?wantedCollections=app.bsky.feed.post&wantedDids=$DID" }
    const val LIST = "https://public.api.bsky.app/xrpc/app.bsky.feed.getAuthorFeed?actor=$DID&filter=posts_no_replies&limit=5"
    private val STORES = Regex("best\\s?buy|walmart|\\btarget\\b|game\\s?stop|amazon|tcg\\s?player", RegexOption.IGNORE_CASE)
    private val GONE = Regex("\\b(sold out|out of stock|gone|no longer|ended|closed)\\b", RegexOption.IGNORE_CASE)
    class Post(val id: String, val text: String, val at: Long)

    /** Is this post a restock at a store's own price? -> its words on one line, or null (gone again, a reseller, something else). */
    fun restock(text: String?): String? {
        val l = (text ?: return null).split("\n").map { it.trim() }.filter { it.isNotEmpty() }
        if (l.size < 2) return null
        val rest = l.drop(1).joinToString(" ")
        if (!STORES.containsMatchIn(rest) || GONE.containsMatchIn(rest) || rest.contains("resell", ignoreCase = true)) return null
        return l.joinToString(" | ").take(600)
    }
    fun time(s: String?): Long = try { java.time.OffsetDateTime.parse(s).toInstant().toEpochMilli() } catch (e: Exception) { 0L }
    /** One line of the live connection -> the new post in it, or null; [mark] gets the connection's own place (to go on from there). */
    fun live(json: String?, mark: (Long) -> Unit = {}): Post? {
        val o = MiniJson.obj(json) ?: return null
        o["time_us"].asLong()?.let(mark)
        val c = o["commit"].asMap() ?: return null
        if (o["did"].asStr() != DID || c["operation"].asStr() != "create" || c["collection"].asStr() != "app.bsky.feed.post") return null
        val r = c["record"].asMap() ?: return null
        if (r["reply"] != null) return null
        return Post(c["rkey"].asStr() ?: return null, r["text"].asStr() ?: "", time(r["createdAt"].asStr()))
    }
    /** The list of its latest posts, oldest first. */
    fun list(json: String?): List<Post> = (MiniJson.obj(json)?.get("feed").asList()).mapNotNull { x ->
        val m = x.asMap() ?: return@mapNotNull null
        if (m["reason"] != null) return@mapNotNull null
        val p = m["post"].asMap() ?: return@mapNotNull null; val r = p["record"].asMap() ?: return@mapNotNull null
        Post((p["uri"].asStr() ?: return@mapNotNull null).substringAfterLast('/'), r["text"].asStr() ?: "", time(r["createdAt"].asStr()))
    }.reversed()
}
