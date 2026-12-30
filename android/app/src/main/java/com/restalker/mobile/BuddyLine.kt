package com.restalker.mobile

import com.restalker.mobile.core.Buddy
import com.restalker.mobile.core.Central
import com.restalker.mobile.core.Ws

/** 1.1.22: Restock Buddy's posts, read live while this phone watches - one quiet connection (nothing is sent, a post arrives by itself); while
 *  it is down, the list of its latest posts once a minute. A post about a product you watch makes this phone look at that store at once. */
object BuddyLine {
    private const val OFF_FILE = "restockbuddy_off.txt"
    @Volatile private var thread: Thread? = null
    @Volatile private var ws: Ws? = null
    @Volatile var heardN = 0; private set
    @Volatile var matchedN = 0; private set
    @Volatile private var connects = 0
    @Volatile private var error = ""
    @Volatile var heardAt = 0L; private set                 // when its posts were last reachable
    private val seen = LinkedHashSet<String>()
    @Volatile private var began = 0L
    /** Tests: other addresses. */ @Volatile var live: List<String> = Buddy.LIVE
    @Volatile var list: String = Buddy.LIST
    @Volatile var gapMs = 60_000L
    /** Tests: how the list is asked for (Android lets an app read no plain address, so the stand-in on the phone itself is read another way). */ @Volatile var ask: (String) -> String = { get(it) }
    @Volatile var quietMs = 300_000L
    /** (a test build reads nothing from outside unless a test asks for it) */ @Volatile var inTests = false

    fun on(): Boolean = !Central.off("restockbuddy") && try { RkApp.store().readFile(OFF_FILE)?.trim() != "1" } catch (e: Exception) { true }
    fun set(on: Boolean) { try { RkApp.store().writeFile(OFF_FILE, if (on) "0" else "1"); RkApp.store().log("Trackers: ${Buddy.NAME} ${if (on) "is heard for restock alerts" else "is no longer read"}.") } catch (e: Exception) { }; check(); try { RkApp.changed() } catch (e: Exception) { } }

    /** Every minute while watching, and when its switch is moved: runs or ends as it should. */
    @Synchronized fun check() {
        val s = try { RkApp.store().settings() } catch (e: Exception) { return }
        val want = (!BuildConfig.DEBUG || inTests) && WatchService.instance != null && s.watching && on() && com.restalker.mobile.core.WatchHours.inside(s, System.currentTimeMillis())
        val t = thread
        if (want && (t == null || !t.isAlive)) { began = System.currentTimeMillis(); thread = Thread({ loop() }, "restockbuddy").also { it.isDaemon = true; it.start() } }
        else if (!want && t != null) stop()
    }
    @Synchronized fun stop() { thread = null; try { ws?.close() } catch (e: Exception) { }; ws = null }

    private fun take(p: Buddy.Post) {
        synchronized(seen) { if (!seen.add(p.id)) return; while (seen.size > 300) seen.remove(seen.first()) }
        if (p.at < began - 120_000L) return                                                       // (history, not news)
        val words = Buddy.restock(p.text) ?: return
        heardN++
        try { if (Trackers.post(Buddy.NAME, words).isNotEmpty()) matchedN++ } catch (e: Exception) { }
    }
    private fun loop() {
        val me = Thread.currentThread(); var k = 0; var wait = 2_000L; var cur = 0L; var asked = 0L
        while (thread === me) {
            val t0 = System.currentTimeMillis(); var again = false
            try {
                val ways = Central.feedLive().ifEmpty { live }
                val w = Ws(ways[k % ways.size] + (if (cur > 0) "&cursor=${maxOf(cur, (System.currentTimeMillis() - 600_000L) * 1000L) - 5_000_000L}" else ""), 20_000); ws = w; connects++; error = ""; heardAt = System.currentTimeMillis()
                if (cur == 0L) cur = heardAt * 1000L                                             // (what comes while a line is opened anew is not lost)
                var ping = System.currentTimeMillis()
                while (thread === me && w.open) {
                    val m = w.recv(10_000); val now = System.currentTimeMillis()
                    if (m != null) Buddy.live(m) { cur = it }?.let { take(it) }
                    if (m != null) heardAt = now
                    if (now - ping >= 60_000L) { ping = now; w.ping() }
                    // (this server answers no ping, seen on the real network: a line that is silent for 5 minutes is opened anew from the place where
                    //  it stopped, and the list is asked once at the same time - a dead line costs at most these minutes)
                    if (now - w.lastRx > quietMs) { again = true; break }
                }
            } catch (e: InterruptedException) { return } catch (e: Exception) { error = (e.message ?: e.javaClass.simpleName).take(80) } finally { try { ws?.close() } catch (e: Exception) { }; ws = null }
            if (thread !== me) return
            if (again || System.currentTimeMillis() - t0 > 60_000L) wait = 2_000L
            k++
            if (System.currentTimeMillis() - asked >= gapMs) { asked = System.currentTimeMillis(); try { val l = Buddy.list(ask(Central.feedList() ?: list)); if (l.isNotEmpty()) heardAt = asked; l.forEach { take(it) } } catch (e: Exception) { error = ("the list: " + (e.message ?: e.javaClass.simpleName)).take(80) } }
            try { Thread.sleep(minOf(wait, gapMs)) } catch (e: InterruptedException) { return }
            wait = minOf(300_000L, wait * 2)
        }
    }
    fun get(url: String): String {
        val c = java.net.URL(url).openConnection() as java.net.HttpURLConnection
        c.connectTimeout = 10_000; c.readTimeout = 10_000; c.setRequestProperty("User-Agent", "RestalkerMobile")
        try { return c.inputStream.use { i -> val b = java.io.ByteArrayOutputStream(); val x = ByteArray(8192); while (b.size() < 400_000) { val n = i.read(x); if (n < 0) break; b.write(x, 0, n) }; b.toString("UTF-8") } } finally { c.disconnect() }
    }
    fun reached(): Boolean = System.currentTimeMillis() - heardAt < quietMs + 120_000L
    fun status(): String = "Restock Buddy (1.1.22): " + (if (!on()) "off" else if (thread == null) "not read now (not watching)" else if (ws?.open == true) "read live" else "its live line is down, the list is asked") +
        "; connected $connects time(s), restocks heard $heardN, about a watched product $matchedN" + (if (error.isNotEmpty()) "; last problem: $error" else "")
}
