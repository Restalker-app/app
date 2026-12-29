"""the proposed changes, applied to this copy only"""
import sys,re,os
v=sys.argv[1]
def sub(f,a,b,n=1):
    s=open(f).read(); assert s.count(a)>=1,(f,a[:60]); open(f,'w').write(s.replace(a,b))
M='app/src/main/'; UI=M+'java/com/restalker/mobile/ui/MainActivity.kt'
# 1+2) edge to edge without the old calls: the bars are clear by the app's THEME; the window is opened up by the one current call
sub(UI,'import androidx.activity.enableEdgeToEdge\n','')
sub(UI,'try { enableEdgeToEdge() } catch (e: Throwable) { }','''try {
            androidx.core.view.WindowCompat.setDecorFitsSystemWindows(window, false)
            androidx.core.view.WindowInsetsControllerCompat(window, window.decorView).apply { isAppearanceLightStatusBars = true; isAppearanceLightNavigationBars = true }
        } catch (e: Throwable) { }''')
def res(d,body):
    os.makedirs(M+'res/'+d,exist_ok=True); open(M+'res/'+d+'/themes.xml','w').write('<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'+body+'</resources>\n')
base='''        <item name="android:statusBarColor">@android:color/transparent</item>
        <item name="android:navigationBarColor">%s</item>
        <item name="android:windowLightStatusBar">true</item>
'''
S='    <style name="Rk" parent="android:Theme.Material.Light.NoActionBar">\n%s    </style>\n'
res('values',S%(base%'#66000000'))
res('values-v27',S%(base%'@android:color/transparent'+'        <item name="android:windowLightNavigationBar">true</item>\n'))
res('values-v30',S%(base%'@android:color/transparent'+'        <item name="android:windowLightNavigationBar">true</item>\n        <item name="android:windowLayoutInDisplayCutoutMode">always</item>\n'))
s=open(M+'AndroidManifest.xml').read()
a='''            android:name=".ui.MainActivity"
            android:exported="true"'''
assert a in s; open(M+'AndroidManifest.xml','w').write(s.replace(a,a+'\n            android:theme="@style/Rk"'))
# 3) R8 may work on the app's own code too; only what is called from the page parts by name keeps its name
p='app/proguard-rules.pro'; s=open(p).read(); assert '-keep class com.restalker.mobile.** { *; }\n' in s
open(p,'w').write(s.replace('-keep class com.restalker.mobile.** { *; }\n',''))
sub('app/build.gradle.kts','isMinifyEnabled = true\n','isMinifyEnabled = true\n            isShrinkResources = true\n')
g=open('gradle.properties').read()+'\nandroid.r8.optimizedResourceShrinking=true\n'
if v=='fix8': sub('build.gradle.kts','version "8.7.3"','version "8.13.2"')
else:
    sub('build.gradle.kts','version "8.7.3"','version "9.0.1"'); s=open('build.gradle.kts').read(); open('build.gradle.kts','w').write(s.replace('2.0.21','2.2.21'))
    g+='android.builtInKotlin=false\nandroid.newDsl=false\n'
open('gradle.properties','w').write(g)

# 4) turning, folding or splitting the screen no longer rebuilds the page (Google Play, April 2027: what is typed, open and scrolled stays)
if v in ('fix10','fix11'):
    s=open(M+'AndroidManifest.xml').read()
    ALL='orientation|screenSize|smallestScreenSize|screenLayout|keyboard|keyboardHidden|navigation|uiMode|density|fontScale|layoutDirection'
    a='android:configChanges="orientation|screenSize|screenLayout|keyboardHidden"'; assert s.count(a)==1
    s=s.replace(a,'android:configChanges="%s"'%ALL)
    b='android:theme="@style/Rk"'; assert s.count(b)==1
    s=s.replace(b,b+'\n            android:configChanges="%s"'%ALL); open(M+'AndroidManifest.xml','w').write(s)

# 5) Android 12+ may refuse to let the watching start again by itself after it closed the app - that ended in a crash (reports 198, 404: Pixel, Android 17)
if v=='fix11':
    f='app/src/main/java/com/restalker/mobile/WatchService.kt'
    sub(f,"""        ServiceCompat.startForeground(this, Notifier.ONGOING_ID, n,
            if (Build.VERSION.SDK_INT >= 34) ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE else 0)
""","""        try {
            ServiceCompat.startForeground(this, Notifier.ONGOING_ID, n,
                if (Build.VERSION.SDK_INT >= 34) ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE else 0)
        } catch (e: Throwable) {
            refused = true
            RkApp.store().log("! Android closed the app and does not let it watch again by itself - tap the message to go on. (Settings, Watching: Allow keeps it running.)")
            try { Notifier.pcSilent(this, "Restalker stopped watching", "Android closed it. Tap to watch again.") } catch (e2: Throwable) { }
            stopSelf(); return
        }
""")
    sub(f,"    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {\n","    private var refused = false\n    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {\n        if (refused) return START_NOT_STICKY\n")
    sub(f,"    override fun onDestroy() {\n","    override fun onDestroy() {\n        if (refused) { super.onDestroy(); return }\n")
