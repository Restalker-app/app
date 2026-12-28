#!/bin/bash
# usage: notices.sh now|fix8|fix9
V=$1; cd "$(dirname "$0")/.."; mkdir -p ../found
if [ $V != now ]; then python3 ci/notices_patch.py $V || exit 1; fi
gradle --no-daemon -q -PrkEdition=play :app:bundlePlay :app:assemblePlay 2>&1 | tail -60
AAB=$(ls app/build/outputs/bundle/play/*.aab) || { echo "NO BUNDLE"; exit 1; }
ls -la $AAB app/build/outputs/apk/play/*.apk
echo "== R8 figures in the bundle"; unzip -l $AAB | grep -i "BUNDLE-METADATA"; for f in $(unzip -Z1 $AAB | grep -i "r8.json\|r8-metadata\|/r8"); do unzip -p $AAB "$f" | head -c 6000; echo; done
rm -rf /tmp/x; mkdir /tmp/x; unzip -q -o $AAB 'base/dex/*' -d /tmp/x; D=$(ls $ANDROID_HOME/build-tools/*/dexdump | sort -V | tail -1)
cp app/build/outputs/mapping/play/mapping.txt ../found/mapping-$V.txt 2>/dev/null
for d in /tmp/x/base/dex/*.dex; do $D -d $d; done > /tmp/x/all.txt
python3 ci/notices_scan.py /tmp/x/all.txt app/build/outputs/mapping/play/mapping.txt
