#!/bin/bash
# Hämtar allt på nytt och bygger appens datafiler i ./app. Körs i en egen mapp.
cd "$(dirname "$0")" && mkdir -p app && rm -f fonder.ok kal.json nya.json
python3 -c "import yfinance,curl_cffi" 2>/dev/null || pip install -q yfinance curl_cffi
node lists.js || { sleep 20; node lists.js; } || exit 1
python3 pl.py > pl.log 2>&1 & python3 ibf.py > ibf.log 2>&1 &
python3 fonder.py > fonder.log 2>&1 && touch fonder.ok &
python3 kalender.py > kal.log 2>&1 &
python3 fetch.py 2>&1 | tee fetch.log
python3 fill.py 2>/dev/null
wait
# ett avbrott hos källan ska inte ta bort kvällens fonder: ett nytt försök
[ -f fonder.ok ] || { echo FEL fonder, försöker igen; tail -5 fonder.log; python3 fonder.py > fonder.log 2>&1 && touch fonder.ok; }
python3 build.py > build.log 2>&1 || { echo FEL build; tail -5 build.log; exit 1; }
# räntan och inflationen läggs i meta.json. Misslyckas det behålls gårdagens
python3 makro.py > makro.log 2>&1 || { echo FEL makro; tail -5 makro.log; }
# råvarupriserna läggs också i meta.json, efter makro.py
python3 ravaror.py > ravaror.log 2>&1 || { echo FEL ravaror; tail -5 ravaror.log; }
python3 hbuild.py > hbuild.log 2>&1 || { echo FEL hbuild; tail -5 hbuild.log; }
python3 ibuild.py > ibuild.log 2>&1 || { echo FEL ibuild; tail -5 ibuild.log; }
# fonderna hämtas samtidigt som aktierna. Ny tid på filerna, så att check.py ser att de är från samma körning
[ -f fonder.ok ] && touch app/fonder.json app/ppm.json app/fond-*.json || { echo FEL fonder; tail -5 fonder.log; }
node algoritmer.js || echo FEL algoritmer
node linjer.js || echo FEL linjer
node nyheter.mjs || echo FEL nyheter
[ -f kal.json ] || { echo FEL kalender; tail -5 kal.log; }
python3 reaktion.py > reaktion.log 2>&1 || { echo FEL reaktion; tail -5 reaktion.log; }
echo BYGGT
