#!/bin/bash
# Installerar apk:n i en emulator, startar den två gånger och kontrollerar att den inte kraschar. Användning: prova.sh fil.apk namn
P=app.aktieanalys.twa; N=$2; mkdir -p bilder
adb uninstall $P >/dev/null 2>&1; adb install -r "$1" || exit 1
fel=0
for i in 1 2; do
  adb logcat -c; adb shell am force-stop $P; adb shell monkey -p $P -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1; sleep 25
  adb exec-out screencap -p > bilder/$N-$i.png
  echo "--- $N start $i"; adb shell dumpsys activity activities | grep -m2 -E "ResumedActivity|topResumed"
  adb logcat -d > bilder/$N-$i.log
  if grep -A12 "FATAL EXCEPTION" bilder/$N-$i.log | grep -q "Process: $P"; then echo "KRASCH"; grep -A8 "Process: $P" bilder/$N-$i.log | cut -c1-260; fel=1; else echo "ingen krasch"; fi
done
exit $fel
