#!/bin/bash
# Installerar apk:n i en emulator, startar den två gånger och kontrollerar att den inte kraschar. Användning: prova.sh fil.apk namn
P=app.aktieanalys.twa; N=$2; mkdir -p bilder
adb uninstall $P >/dev/null 2>&1; adb install -r "$1" || exit 1
# Hoppa över Chromes välkomstsida, som annars täcker appen på en helt ny telefon
adb shell am set-debug-app --persistent com.android.chrome
adb shell 'echo "_ --disable-fre --no-first-run --no-default-browser-check" > /data/local/tmp/chrome-command-line'
fel=0
for i in 1 2; do
  adb logcat -c; adb shell am force-stop $P; adb shell monkey -p $P -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1; sleep 25
  adb exec-out screencap -p > bilder/$N-$i.png
  echo "--- $N start $i"; adb shell dumpsys activity activities | grep -m2 -E "ResumedActivity|topResumed"
  adb logcat -d > bilder/$N-$i.log
  if grep -A12 "FATAL EXCEPTION" bilder/$N-$i.log | grep -q "Process: $P"; then echo "KRASCH"; grep -A8 "Process: $P" bilder/$N-$i.log | cut -c1-260; fel=1; else echo "ingen krasch"; fi
  # Första läsningen kan komma innan Chrome har beskrivit sidan för Android, så läs om några gånger
  for j in 1 2 3 4 5 6; do
    adb shell uiautomator dump /sdcard/u.xml >/dev/null 2>&1; adb shell cat /sdcard/u.xml > bilder/$N-$i.xml
    grep -q "Logga in" bilder/$N-$i.xml && break; sleep 4
  done
  if grep -q "Logga in" bilder/$N-$i.xml; then echo "inloggningen visas"; else echo "FEL: inloggningen syns inte"; fel=1; fi
  if grep -q "url_bar" bilder/$N-$i.xml; then echo "OBS: adressfält syns"; else echo "inget adressfält"; fi
done
echo "--- $N notiser"; adb logcat -c; timeout 120 node "$(dirname "$0")/prova-notis.mjs" || fel=1
adb logcat -d > bilder/$N-notis.log; if grep -A12 "FATAL EXCEPTION" bilder/$N-notis.log | grep -q "Process: $P"; then echo KRASCH; grep -A8 "Process: $P" bilder/$N-notis.log | cut -c1-260; fel=1; fi
exit $fel
