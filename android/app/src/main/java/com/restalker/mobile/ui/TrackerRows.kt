package com.restalker.mobile.ui

import android.content.Intent
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.KeyboardArrowRight
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.restalker.mobile.Trackers

/** 1.1.21 (the owner, 2026-12-28, of the PC: "an easy route to open the trackers when i need to see if they are logged in ... revise tracker
 *  notifications or sign in as needed. Remember that both the PC and mobile versions should all have the same features"): a tracker's name
 *  opens its app; one that is not on this phone, its page in the Play Store; one Android does not let us start, its notification settings. */
fun openTracker(ctx: android.content.Context, pkg: String, here: Boolean): Boolean {
    val go = listOfNotNull(
        if (here) try { ctx.packageManager.getLaunchIntentForPackage(pkg) } catch (e: Exception) { null } else Intent(Intent.ACTION_VIEW, android.net.Uri.parse("market://details?id=$pkg")),
        if (here) Intent(android.provider.Settings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(android.provider.Settings.EXTRA_APP_PACKAGE, pkg)
        else Intent(Intent.ACTION_VIEW, android.net.Uri.parse("https://play.google.com/store/apps/details?id=$pkg")))
    for (i in go) try { ctx.startActivity(i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)); return true } catch (e: Exception) { }
    return false
}

/** Settings, "Trackers on this phone". 1.1.19 (owner, 2026-12-14: "There is no context for what this is or why it is needed ... it
 *  shouldn't say it lists all trackers on the phone"): one line of what it is, EVERY tracker app on this phone with its switch and
 *  its numbers (alerts heard, about a product you watch), and "Add an app" for one Restalker does not know. Only tracker apps are
 *  read; nothing of an alert is kept. */
@Composable
fun TrackerRows() {
    val ctx = LocalContext.current
    val tick by produceState(0L) { while (true) { value = System.currentTimeMillis(); kotlinx.coroutines.delay(1500) } }
    val allowed = remember(tick) { Trackers.allowed(ctx) }
    val apps = remember(tick) { Trackers.apps(ctx) }
    var adding by remember { mutableStateOf(false) }
    Text("Restock alerts from your tracker apps make this phone look at once. Only tracker apps are read.", fontSize = 13.sp, color = Look.Muted, lineHeight = 18.sp,
        modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 10.dp).testTag("trackers"))
    // 1.1.22: a tracker that posts in public: nothing to install, nothing to allow
    val buddyOn = remember(tick) { com.restalker.mobile.BuddyLine.on() }
    Row(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 6.dp), verticalAlignment = Alignment.CenterVertically) {
        Column(Modifier.weight(1f).clickable { try { ctx.startActivity(Intent(Intent.ACTION_VIEW, android.net.Uri.parse(com.restalker.mobile.core.Buddy.PAGE)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)) } catch (e: Exception) { } }.testTag("tracker-open-buddy")) {
            Text("${com.restalker.mobile.core.Buddy.NAME} \u203a", fontSize = 15.sp, fontWeight = FontWeight.SemiBold, color = Look.Navy)
            Text(if (!buddyOn) "Off" else "Its public posts, live. Heard ${com.restalker.mobile.BuddyLine.heardN} · matched ${com.restalker.mobile.BuddyLine.matchedN}", fontSize = 12.sp, color = Look.Muted, modifier = Modifier.testTag("tracker-n-buddy"))
        }
        Switch(buddyOn, { v -> com.restalker.mobile.BuddyLine.set(v) }, Modifier.testTag("tracker-buddy"), colors = Look.sw())
    }
    if (!allowed) {
        Row(Modifier.fillMaxWidth().clickable { try { ctx.startActivity(Intent(android.provider.Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)) } catch (e: Exception) { } }
            .padding(horizontal = 16.dp, vertical = 14.dp).heightIn(min = 24.dp).testTag("trackers-allow"), verticalAlignment = Alignment.CenterVertically) {
            Text("Allow (switch Restalker on)", fontWeight = FontWeight.SemiBold, fontSize = 15.sp, modifier = Modifier.weight(1f))
            Icon(Icons.Filled.KeyboardArrowRight, contentDescription = null, tint = Look.Muted)
        }
    }
    // (1.1.21: every tracker has its row, on this phone or not, on or off - and its name opens it)
    val missing = remember(apps) { Trackers.missing(apps.map { it.first }) }
    apps.forEach { (pkg, label, on) ->
        val (h, m) = Trackers.counts(pkg)
        Row(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 6.dp), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f).clickable { openTracker(ctx, pkg, true) }.testTag("tracker-open-$pkg")) {
                Text("$label \u203a", fontSize = 15.sp, fontWeight = FontWeight.SemiBold, color = Look.Navy)
                Text(if (!allowed) "Tap to sign in or change its alerts" else if (!on && pkg == "com.discord") "Off. Turn on for alerts from the servers you are in." else "Heard $h · matched $m",
                    fontSize = 12.sp, color = Look.Muted, modifier = Modifier.testTag("tracker-n-$pkg"))
            }
            if (allowed) Switch(on, { v -> Trackers.choose(pkg, label, v) }, Modifier.testTag("tracker-$pkg"), colors = Look.sw())
        }
    }
    missing.forEach { (pkg, label) ->
        Row(Modifier.fillMaxWidth().clickable { openTracker(ctx, pkg, false) }.padding(horizontal = 16.dp, vertical = 10.dp).testTag("tracker-get-$pkg"), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text("$label \u203a", fontSize = 15.sp, fontWeight = FontWeight.SemiBold, color = Look.Navy)
                Text("Not on this phone. Tap to get it.", fontSize = 12.sp, color = Look.Muted)
            }
        }
    }
    if (allowed) {
        TextButton(onClick = { adding = true }, modifier = Modifier.padding(horizontal = 8.dp).testTag("trackers-add")) { Text("Add an app") }
    }
    if (adding) {
        val more = remember(tick) { Trackers.addable() }
        AlertDialog(onDismissRequest = { adding = false }, modifier = Modifier.testTag("trackers-add-list"),
            title = { Text("Add a tracker app") },
            text = { Column {
                if (more.isEmpty()) Text("Apps appear here after they send a notification.", fontSize = 13.sp, color = Look.Muted)
                more.take(40).forEach { (pkg, label) ->
                    Text(label, fontSize = 15.sp, modifier = Modifier.fillMaxWidth().clickable { Trackers.choose(pkg, label, true); adding = false }.padding(vertical = 10.dp).testTag("trackers-add-$pkg"))
                }
            } },
            confirmButton = { TextButton(onClick = { adding = false }) { Text("Close") } })
    }
}
