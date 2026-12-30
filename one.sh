P=com.restalker.mobile; B=android/app/build/outputs/apk
adb install -r -g $B/debug/app-debug.apk; adb install -r -g $B/androidTest/debug/app-debug-androidTest.apk
adb logcat -c || true
for t in t8h_restock_buddy_live_list_and_switch t8i_restock_buddy_on_the_real_network t8g_trackerAlert_and_notice; do
  echo "##### $t"; adb shell am instrument -w -r -e debug false -e class $P.PhoneTests#$t $P.test/androidx.test.runner.AndroidJUnitRunner > o.txt 2>&1
  grep -E "^OK|FAILURES|Tests run|INSTRUMENTATION_STATUS: stack=|Assert|assum" o.txt | head -8
done
echo "##### log"; adb logcat -d -v time | grep -i "t8i\|buddy\|cleartext" | tail -20
echo "ONE DONE"
