#!/bin/bash
P=app.aktieanalys.twa; mkdir -p bilder; cd "$(dirname "$0")/.."
start(){ adb shell am force-stop $P; adb shell am force-stop com.android.chrome; adb shell monkey -p $P -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1; sleep 18; }
adb shell am set-debug-app --persistent com.android.chrome
adb shell 'echo "_ --disable-fre --no-first-run --no-default-browser-check" > /data/local/tmp/chrome-command-line'
adb shell dumpsys package com.android.chrome | grep -m1 versionName
s(){ timeout 60 node android/steg.mjs "$1" "$2"; }
adb install -r android/gammal.apk; start
case $1 in
 orord) s titta gammal;;
 ja) s ja gammal;;
 nej) s nej gammal;;
esac
adb install -r android/aktieanalys.apk; start; s titta ny-start1; s ja ny-fraga; start; s ja ny-fraga2
echo "--- slå på i Android"; adb shell pm grant $P android.permission.POST_NOTIFICATIONS; adb shell cmd appops set $P POST_NOTIFICATION allow; start; s ja efter-paslagen
echo "--- ominstallerad"; adb uninstall $P; adb install android/aktieanalys.apk; start; s ja ominstallerad
