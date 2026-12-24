// Bolagens nyheter till aktiesidan. Lägger de senaste i app/detail-*.json (nw) och kopplingen mellan bolagsnamn och aktie i app/nyheter.json.
// Första gången hämtas ungefär ett år bakåt, därefter bara det som är nytt sedan förra kvällen.
import fs from 'node:fs';
const { MARKNADER, sida, nyhet, rensa } = await import('data:text/javascript,' + encodeURIComponent(fs.readFileSync(new URL('../supabase/functions/aktie-nyheter/logik.js', import.meta.url), 'utf8')));
const D = new URL('./', import.meta.url), J = (p) => JSON.parse(fs.readFileSync(new URL(p, D))), har = (p) => fs.existsSync(new URL(p, D));
const S = J('app/stocks.json'), filer = fs.readdirSync(new URL('app/', D)).filter((f) => /^detail-(large|mid|small|fn)\.json$/.test(f)), VIKT = 5, RUT = 4;
const gammal = {}; for (const f of filer) if (har('prev/' + f)) for (const d of J('prev/' + f)) if (d.nw?.length) gammal[d.s] = d.nw;
const forut = har('prev/nyheter.json') ? J('prev/nyheter.json').namn || {} : {}, forsta = Object.keys(gammal).length < 400 || Object.keys(forut).length < 400;
const spara = (n) => { for (const f of filer) { const l = J('app/' + f); for (const d of l) { const x = n[d.s]; if (x?.length) d.nw = x; else delete d.nw; } fs.writeFileSync(new URL('app/' + f, D), JSON.stringify(l)); } };

/* Namnen skrivs olika: "Volvo, AB", "Ericsson, Telefonab. L M". Jämför orden, utan bolagsform och ordning. */
const FORM = new Set('ab aktiebolag aktiebolaget publ plc ltd oyj abp asa inc corp corporation se nv sa as hf limited the telefonab telefonaktiebolaget lm l m investmentab inv bank ag'.split(' ')), SVAG = new Set('group holding international sweden nordic of'.split(' '));
const nyckel = (n, svag) => [...new Set(n.toLowerCase().replace(/ø/g, 'o').replace(/æ/g, 'ae').replace(/p\.l\.c/, 'plc').normalize('NFKD').replace(/[\u0300-\u036f]/g, '').replace(/\([^)]*\)/g, ' ').replace(/aktiebolag(et)?/g, ' ').replace(/[^a-z0-9]+/g, ' ').trim().split(' '))].filter((w) => w && !FORM.has(w) && !(svag && SVAG.has(w))).sort().join(' ');
const HAND = { 'ERIC-B.ST': 'Ericsson, Telefonab. L M', 'SCA-B.ST': 'Svenska Cellulosa AB SCA', 'KINV-B.ST': 'Kinnevik, Investment AB', 'LATO-B.ST': 'Latour, Investmentab.', 'GOTL-B.ST': 'Rederiaktiebolaget Gotlandsbolaget', 'HASKO-B.ST': 'Hasko Invest AB (publ)', 'EPIS-B.ST': 'Episurf AB', 'MANG.ST': 'Mangold AB', 'AGES-B.ST': 'AGES Industries AB', 'UTG.ST': 'Unlimited Travel Group AB' };
function koppla(bolag) {
  const namn = {}, A = {}, B = {}, add = (c, s) => { (namn[c] ??= []).includes(s) || namn[c].push(s); };
  for (const c of bolag) { const k = nyckel(c), v = nyckel(c, 1); if (k) (A[k] ??= []).push(c); if (v) (B[v] ??= []).push(c); }
  for (const o of S) {
    if (HAND[o.s]) { add(HAND[o.s], o.s); continue; }
    const k = nyckel(o.n), v = nyckel(o.n, 1), t = A[k] || (B[v]?.length === 1 ? B[v] : []);
    t.forEach((c) => add(c, o.s));
  }
  return namn;
}
try {
  const items = [], bolag = new Set(Object.keys(forut)), tak = forsta ? 9800 : 2000, grans = forsta ? '0' : Object.values(gammal).reduce((a, l) => (l[0][0] > a ? l[0][0] : a), '0').slice(0, 10);
  // läser minst två dagar bakåt från den senast sparade nyheten, så att inget faller mellan
  const g = forsta ? '0' : new Date(Date.parse(grans) - 2 * 864e5).toISOString().slice(0, 10);
  await Promise.all(MARKNADER.map(async (m) => { for (let s = 0; s < tak; s += 200) { const l = await sida(m, s, 200); items.push(...l); if (l.length < 200 || l.at(-1).published < g) break; } }));
  fs.writeFileSync(new URL('nya.json', D), JSON.stringify(items.map((i) => ({ company: i.company, published: i.published, headline: i.headline, messageUrl: i.messageUrl, cnsCategory: i.cnsCategory, language: i.language }))));
  items.forEach((i) => bolag.add(i.company));
  const namn = koppla(bolag), ny = {}; for (const i of items) { const n = nyhet(i); if (n) for (const s of namn[i.company] || []) (ny[s] ??= []).push(n); }
  const ut = {}; for (const o of S) { const l = rensa([...(ny[o.s] || []), ...(gammal[o.s] || [])]); let a = 0, b = 0; const v = l.filter((x) => (x[5] ? ++b <= RUT : ++a <= VIKT)); if (v.length) ut[o.s] = v; }
  spara(ut); fs.writeFileSync(new URL('app/nyheter.json', D), JSON.stringify({ namn }));
  console.log(`nyheter för ${Object.keys(ut).length} aktier, ${Object.keys(namn).length} bolag kopplade, ${items.length} lästa${forsta ? ' (första gången)' : ''}`);
  if (process.env.VISA) console.log('utan nyheter:', S.filter((o) => !ut[o.s]).map((o) => o.n).join(', '));
} catch (e) { spara(gammal); console.log('FEL nyheter, gårdagens behålls:', String(e)); process.exitCode = 1; }
