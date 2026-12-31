# Aktieanalys

Privat webbapp (PWA) för svenska aktier. Användaren är nybörjare på aktier och inte tekniker: skriv enkel svenska.

## Uppbyggnad
- Statisk PWA utan byggsteg, samma upplägg som PT-kingen: `index.html`, `app.css`, `app.js` (alla vyer), `rules.js` (nyckeltal och experternas regler), `school.js` (aktieskolan), `cloud.js` (inloggning, Supabase, offline), `sw.js`.
- Hosting: Vercel, kopplat till `main`. `pipeline/` och `supabase/` läggs inte ut på webben (`.vercelignore`).
- Version: `APP_VERSION` i `cloud.js`, `v` i `version.json` och `CACHE` i `sw.js` har samma nummer och höjs vid varje ändring av appen. Skriv vad som är nytt i `notes`. Jobbet "Versionskoll" kontrollerar det.
- Nya filer ska in i `SHELL` i `sw.js`.
- Utseende: `localStorage.tema` (`light`/`dark`, saknas = som telefonen) sätter `data-theme`. Använd bara färgvariablerna i `app.css`. Typsnittet Figtree ligger i `fonts/`.
- Navigering: fem flikar längst ner (Hem, Mina innehav, Vädret, Upptäck, Skola), övriga sidor har en tillbakaknapp. `FLIK` och `TOPP` i `app.js` styr det. Skärmbredd under 700 px (`MOB`) ger listor (`rad()`), bredare ger tabeller.
- Omdesignen byggs i tre steg enligt godkända skisser: 1 meny, stil och listor (version 7), 2 aktiesidan (version 8), 3 Hem och Mina aktier (version 9).
- Hem visar börserna (`vMarkets`, även `#marknader`). Mina innehav visar portföljerna (`vPort`), med flikarna Äger, Bevakar och Pension: summan, varje portfölj, kurvan, alla innehav och nytt om aktierna (`nytt()`: bolagens nyheter och aktiehusens råd två veckor bakåt, rådet ska alltid stå med). Så vill användaren ha det. En portfölj öppnas på `#portfolj~id`. En värdekurva får bara bygga på sparade värden, aldrig räknas ut bakåt.
- `app.js` talar med lagringen genom `window.aktieLoad(fil)` och `window.claude.use('db'|'user')`, som `cloud.js` tillhandahåller.

- Aktiesidan (`vStock`) visar det viktigaste. Resten ligger på undersidor, `#aktie-X~nyckeltal`, `~bokslut`, `~om`, `~algoritmer`, `~rad`, `~innehav`, `~reaktion`, `~krav` och `~anteckning` (`DEL`, `vDel`). Det ska alltid synas på aktiesidan om någon algoritm passar. `fragor()` ger de fyra svaren under "Så ser bolaget ut": jämförelse med mitten av branschen, egna svar för banker och investmentbolag, och uppgift som saknas ska sägas rent ut.

## Portföljer
- Raden `port` i `aktie_docs`: `{list:[{s,q,p,k}], namn:[{id,n}]}`. `k` är portföljens id, den första heter `min`. `vald()` läser vilken portfölj som är öppen ur adressen och är tom i översikten. `ihop()` slår ihop samma aktie från flera portföljer.
- Raden `varde` skrivs bara av `aktie_spara_varde()` (schemat `aktie-varde`, vardagskvällar när börsen har handlat): `[dag, värde, betalat, {portfölj:[värde, betalat]}]`. Appen läser den och ritar kurvan (`kurva`, `ritaKurva`) från tre sparade kvällar. Uträkningen ska ge samma svar som `calcP()`.
- Aktien väljs i en egen förslagslista (`#psl`), inte `datalist`: telefonens inbyggda låg kvar när man ångrade sig.

## Fonder och pension
- `pipeline/fonder.py` hämtar Avanzas öppna fondlista och Pensionsmyndighetens fondtorg (öppna adresser, inga nycklar) samtidigt som aktierna. Raderna `fonder` och `ppm` är listor med kolumnnamn i `k`, `fond-0`..`fond-7` (id modulo 8) och `fond-p` är innehav och beskrivning. `aktie_spara_varde()` läser kolumn 0, 12 och 13 i `fonder`: ändra inte ordningen.
- En fond ligger i `port` och `watch` precis som en aktie, med `s` = `f:<id>`, `q` = andelar och `p` = betalat per andel. Användaren skriver värde och insatt belopp i kronor. PPM-fonder har id `p<nummer>`, ligger i raden `pension` (`{list, namn}`, en del per person) och räknas aldrig in i det totala värdet. Så vill användaren ha det.
- SKAGENs kurser är i svenska kronor fast källorna säger NOK. `valuta()` i `fonder.py` rättar det.
- `jf` är gruppen fonden jämförs med. `fondfragor()` ger fyra svar (avgift, utveckling, risk, spridning), `betyg()` väger ihop dem, `basta()` är listan. Fonder prövas aldrig mot aktiernas algoritmer.
- AP7 Såfa till och med 55 år följer AP7 Aktiefond. Från 56 år (`p100010g`) finns ingen dagskurs, så värdet står still tills det skrivs om.
- Fondernas kurs är en dag gammal. Därför gäller dagens ändring bara aktierna.

## Skolans ämnen
- Lektioner med `fond:1` gäller fonder: de prövas i `skolfond()` och visas inte på aktiesidan.
- `amne(id,o)` prövar en aktie mot en lektions tumregler. `skolkort` visar alla ämnen på aktiesidan, `skolmot` visar portföljerna eller de bevakade i lektionen, `pfamne` det som gäller hela portföljen. Gränserna ska vara de som lektionen lär ut. Priset tas från `fragor()`, så att sidan aldrig säger emot sig själv.

## Kortnamn
Avanza byter ibland kortnamn på en aktie (julafton 2026: Nordea och Tieto, och kvällens hämtning stannade). `pipeline/namn.py` översätter till det id som appen använder. Samma tabell finns som `AL` i `aktie-kurs`. Loggen skriver `BORTA sedan sist` när en aktie försvinner: kontrollera då om den bara har bytt namn, för annars syns den inte i användarens innehav.
## Reaktioner, rapporter, jämförelse och anteckningar
- `pipeline/kalender.py` hämtar rapportdagar (Avanzas aktiesidor) och `pipeline/reaktion.py` räknar ut hur aktierna har reagerat, jämfört med OMXSPI och med tio års dagskurser från Yahoo. Raderna: `kalender` (nästa rapport, typisk rörelse och börsrasen), `reaktion-*` (detaljer) och `besked` (det som behövs till nästa kväll, läses inte av appen). Saknas en aktie i `besked` hämtas hela dess historik hos Nasdaq. Det första året styr Avanzas datum, äldre rapporter hittas på kategori och rubrik.
- Texten ska säga hur mycket aktien brukar röra sig, aldrig åt vilket håll den går nästa gång. Minst sex rapporter krävs. "Typisk" är mitten av de 20 senaste.
- `krav(o)` räknar ut hur snabbt vinsten måste växa i tio år för en viss avkastning, om P/E då är 15 (`PEN`). Visas inte för investmentbolag eller bolag med förlust.
- `#jamfor~aktie-A~aktie-B` jämför två aktier (`vJamfor`). Ämnena räknas med `amne()`, så att svaren är desamma som på aktiesidan.
- Raden `anteckning` i `aktie_docs`: `{list:[{s,k,v,t,ok}]}`. Har en rapport kommit efter `ok` eller `t` visas anteckningen igen (`attLasa`).
- Notisen `rapport` kommer på kvällen, högst tre dagar före en bekräftad rapport, och när en anteckning bör läsas igen.

## Vädret (makro och mikro)
- `#vadret` (`vWeather`) visar styrräntan, KPI och KPIF sedan 1980 och hur branscherna gick när räntan steg och sjönk. Egen flik längst ner: så vill användaren ha det.
- `makro.json` följer med appen: serierna som reserv, `per` (två avslutade ränteperioder) och `sec` (`[antal bolag, mitten i %]` per bransch). `sec` räknas inte om. `pipeline/makro.py` hämtar varje kväll serierna och senaste ränteändringen från Riksbanken och SCB och lägger dem i `meta` under `makro`, så att ingen ny rad behövs i `aktie_data`. `getMac()` lägger ihop dem och tar de nyaste.
- Råvarorna (`ravaror()`, texterna i `RAV`): `pipeline/ravaror.py` hämtar priserna varje kväll efter `makro.py` och lägger dem i `meta` under `ravaror`. Terminerna byter kontrakt då och då, och kontrakten kostar olika. Därför räknas veckan på samma kontrakt (`kontrakt()`), annars kan till och med plus bli minus. SE4 jämför snitt för sju dagar, eftersom en enskild dag säger lite. Texten väljs efter ändringen på ett år (gräns 10 %). Procenten är inte gröna eller röda: ett högre pris är bra för några och dåligt för andra.
- Rutan Skogen och trädet: `skogen()` räknar ut allt, `vMm` visar det kort på aktiesidan och `vSkogen` hela rutan på `#aktie-X~skogen`. Kursen i ränteperioderna kommer från `detail-*`, som bara har fem år: från maj 2027 saknas starten på den första perioden, och då visas "Kurshistorik saknas".
- Filtren Tål räntehöjningar och Vallgrav ligger i `CON`. Ämnet `makro` i `amne()` har samma gränser som lektionen Skogen och träden.

## Nyheter
- Bolagens egna besked från Nasdaqs öppna flöde (`api.news.eu.nasdaq.com`). Bara rubrik, datum och länk sparas. Nasdaqs villkorssida gick inte att läsa när det byggdes: håll hämtningen liten och visa inte flödet öppet utan inloggning.
- Kvällen: `pipeline/nyheter.mjs` lägger de senaste i `detail-*` (`nw`) och kopplingen bolagsnamn till aktie i `nyheter`. Namn som inte går att koppla läggs i `HAND`.
- Dagen: funktionen `aktie-nyheter` (schemat med samma namn, två gånger i timmen på vardagar) skriver de fyra senaste dagarna i `nyheter-nu`. Båda delar `logik.js`.

## Supabase
- Projektet delas med flera andra appar. Rör bara tabeller som börjar med `aktie_` och funktionerna `aktie-ingest` och `aktie-kurs`, schemat `aktie-kurser` och nyckeln `aktie_cron` i valvet.
- `aktie_access`: konton som får använda appen (läggs till med service role). Inloggningen delas med PT-kingen, därför räcker det inte att vara inloggad.
- `aktie_docs`: det egna, en rad per dokument: `port`, `watch`, `hus`, `skola`, `pension`, `anteckning` och en rad per egen algoritm.
- `aktie_data`: siffrorna, en rad per fil (`stocks`, `markets`, `meta`, `houses`, `inv`, `detail-*`, `algoritmer`, `linjer`, `nyheter`, `nyheter-nu`, `fonder`, `ppm`, `fond-*`, `kalender`, `besked`, `reaktion-*`). `linjer` är de små kurslinjerna i listorna, från `pipeline/linjer.js`. En ny fil måste läggas till i `NAMES` i `aktie-ingest` innan den skickas.

## Listor
- Appen har bara Large, Mid och Small Cap samt First North. NGM och Spotlight togs bort på användarens begäran.

## Aktuell kurs
- `aktie-kurs` (kräver inloggning och rad i `aktie_access`) hämtar en akties kurs när aktiesidan öppnas eller användaren trycker på knappen. Källa: Yahoo.

- `{alla:true}` till samma funktion ger alla kurser (Avanzas öppna lista), sparade i raden `kurser` i `aktie_data`. Schemat `aktie-kurser` (pg_cron) hämtar varje kvart på vardagar när börsen är öppen, även när appen är stängd. Missas en körning hämtar appen själv när den öppnas. En hämtning görs efter stängning om kvällens hämtning saknas. `omrakna()` i `app.js` räknar om nyckeltal som följer kursen. `AL` i funktionen ska vara samma som i `pipeline/build.py`.

## Notiser
- `aktie-notis` skickar web push. Schemat `aktie-notiser` (pg_cron) kör tre minuter efter varje kurshämtning och på kvällen. Inget skickas mellan 22 och 8.
- `logik.js` bestämmer vad som blir en notis: stor rörelse, målkurs (dagtid), algoritmträff, nytt råd (kväll), rapport på gång (kväll) och veckobrev (fredag, av från början). Ändras hur `app.js` räknar algoritmer måste `logik.js` ändras likadant.
- Experternas regler hämtas från raden `algoritmer`, som `pipeline/algoritmer.js` skriver från `rules.js`.
- Tabeller: `aktie_push` (telefoner), `aktie_notis_minne` (förra kvällens läge), `aktie_notis_logg` (samma notis skickas aldrig två gånger). I `aktie_docs`: `notiser` (val), `mal` (målkurser), `senaste` (skrivs av funktionen).
- Nyckelparet ligger i valvet som `aktie_vapid`. Byts det måste alla slå på notiser igen.
- Apk:n behöver `DelegationService` och `NotificationPermissionRequestActivity` i manifestet. `android/prova-notis.mjs` provar det i emulatorn.

## Daglig uppdatering
- `.github/workflows/uppdatera.yml` kör `pipeline/run.sh` på vardagar, `check.py` jämför med förra versionen och `upload.py` skickar godkända filer till `aktie-ingest`.
- Supabase startar hämtningen (`aktie_starta_hamtning()`, schemana `aktie-kvall` och `aktie-kvall-reserv`), eftersom GitHubs eget schema kom flera timmar för sent. Nyckeln `aktie_github` ligger i valvet: en token för bara det här repot med Actions läs och skriv. Saknas den startas inget, och då finns bara GitHubs schema.
- `upload.py` skickar filerna i flera delar, eftersom databasen avbryter det som tar över 8 sekunder (29 december 2026). Kurser och aktier skickas tillsammans och sist: `stocks` visar att kvällen är klar.
- Ändra inte gränserna i `check.py` för att få en körning godkänd.
- `aktie-ingest` godkänner bara GitHubs OIDC-token från det här repots `main`. Byter repot namn måste `REPO` i funktionen ändras.

## Android (apk)
- `android/` bygger ett skal (Trusted Web Activity) som öppnar https://aktieanalys-nine.vercel.app i helskärm via Chrome. Innehållet kommer från webben, så apk:n behöver bara byggas om när adress, namn eller ikon ändras. Höj då `versionCode`.
- Färdig fil: `android/aktieanalys.apk`. När den ändras lägger `android.yml` upp den under Releases (taggen `app`), samma upplägg som Elkoll. `/aktieanalys.apk` på webben leder dit. `.well-known/assetlinks.json` knyter apk:n till webbplatsen med nyckelns fingeravtryck.
- Signeringsnyckeln finns INTE i repot (det är offentligt). Användaren har den som fil. Utan samma nyckel går en ny apk inte att installera över den gamla.
- Bygg: `AKTIE_KEYSTORE=… AKTIE_KEYPASS=… gradle :app:assembleRelease` i `android/`.
- Varje ny apk provas i en emulator (`android/prova.sh`) och läggs bara upp om den startar och visar inloggningen. `ManageDataLauncherActivity` måste finnas i manifestet, annars kraschar appen vid start.
