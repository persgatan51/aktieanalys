// Bolagens egna nyheter från Nasdaqs öppna flöde. Används av både funktionen aktie-nyheter och pipeline/nyheter.js.
// En nyhet = [tid 'ÅÅÅÅ-MM-DD TT:MM', rubrik, kategori, id hos Nasdaq, språk, 1 om rutinbesked]
export const MARKNADER = [['Main Market, Stockholm', 'NordicMainMarkets'], ['First North Sweden', 'NordicFirstNorth']];
export const adress = ([market, globalName], start = 0, limit = 200) => 'https://api.news.eu.nasdaq.com/news/query.action?' + new URLSearchParams({
  type: 'json', showAttachments: 'false', showCnsSpecific: 'true', showCompany: 'true', countResults: 'false', freeText: '', company: '', market, cnscategory: '', fromDate: '', toDate: '',
  globalGroup: 'exchangeNotice', globalName, displayLanguage: 'sv', language: '', timeZone: 'CET', dateMask: 'yyyy-MM-dd HH:mm:ss', limit, start, dir: 'DESC' });
export async function sida(m, start, limit) {
  for (let i = 0; ; i++) {
    try {
      const r = await fetch(adress(m, start, limit), { signal: AbortSignal.timeout(20000) }); if (!r.ok) throw new Error('Nasdaq ' + r.status);
      const t = await r.text(); return JSON.parse(t.slice(t.indexOf('{'))).results.item;
    } catch (e) { if (i > 1) throw e; await new Promise((s) => setTimeout(s, 2000)); }
  }
}
// Besked som kommer ofta och sällan säger något om hur det går för bolaget
const RUTIN = /^(Förändringar i återköpta|Finansiell kalender|Financial Calendar|Totalt? antale?t? |Bolagsordning|Börsmeddelande|Bestämmande av hemstat|NAV kurs|Kallelse till|Notice to convene|Slutliga villkor|Förändringar i rättigheter)/i;
const RUTIN_RUBRIK = /återköp av|aktieåterköp|share (buy-?backs?|repurchases?)|(repurchase|buy-?backs?) of (own )?shares|återköpt|inbjudan till|invit(ation|es) to|bjuder in till|antal(et)? (aktier och )?röster|number of (shares and )?votes|valberedning|nomination committee|kallelse till|notice (of|to) |substansvärde per|net asset value/i;
export const rutin = (kat, rub) => RUTIN.test(kat) || RUTIN_RUBRIK.test(rub);
export function nyhet(i) {
  const id = /[?&]id=(\w+)/.exec(i.messageUrl || '')?.[1], rub = String(i.headline || '').replace(/\s+/g, ' ').trim(), kat = String(i.cnsCategory || '').replace(/\s+/g, ' ').trim();
  if (!id || !rub || !/^\d{4}-\d\d-\d\d \d\d:\d\d/.test(i.published) || !['sv', 'en'].includes(i.language)) return null;
  return [i.published.slice(0, 16), rub.length > 180 ? rub.slice(0, 177).trimEnd() + ' …' : rub, kat, id, i.language, ...(rutin(kat, rub) ? [1] : [])];
}
const min = (x) => Date.parse(x[0].replace(' ', 'T') + 'Z') / 6e4;
// Nyast först, varje nyhet en gång. Finns den på svenska tas den engelska bort (samma kategori inom en halvtimme).
export function rensa(l) {
  const sedd = new Set(), u = l.filter((x) => !sedd.has(x[3]) && sedd.add(x[3])), sv = u.filter((x) => x[4] === 'sv');
  const rub = new Set();
  return u.filter((x) => x[4] === 'sv' || !sv.some((y) => y[2] === x[2] && Math.abs(min(y) - min(x)) <= 30)).sort((a, b) => (a[0] < b[0] ? 1 : a[0] > b[0] ? -1 : 0))
    .filter((x) => { const k = x[0].slice(0, 10) + x[1].toLowerCase(); return !rub.has(k) && rub.add(k); });
}
// namn = { bolagets namn hos Nasdaq: [aktier] }
export function fordela(items, namn) {
  const ut = {};
  for (const i of items) { const n = nyhet(i); if (n) for (const s of Object.hasOwn(namn, i.company) ? namn[i.company] : []) (ut[s] ??= []).push(n); }
  for (const s in ut) ut[s] = rensa(ut[s]);
  return ut;
}
