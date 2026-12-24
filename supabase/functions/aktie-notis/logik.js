// Vad som blir en notis. Ren logik utan nät och databas. Reglerna för algoritmer ska ge samma svar som app.js (pass, inPool, run, judge, calcH, calcI).
export const STD = { rorelse: true, mal: true, algoritm: true, rad: true, rapport: true, vecka: false, pct: 5 };
export const inst = x => { const o = { ...STD }; for (const k in STD) if (typeof x?.[k] === typeof STD[k]) o[k] = x[k]; if (!(o.pct >= 1 && o.pct <= 50)) o.pct = 5; return o; };
const F = new Intl.DateTimeFormat('en-CA', { timeZone: 'Europe/Stockholm', year: 'numeric', month: '2-digit', day: '2-digit', weekday: 'short', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' });
export const lokal = ms => { const p = Object.fromEntries(F.formatToParts(new Date(ms)).map(x => [x.type, x.value])); return { dag: `${p.year}-${p.month}-${p.day}`, vd: p.weekday, min: +p.hour * 60 + +p.minute }; };
const nf = (v, d) => new Intl.NumberFormat('sv-SE', { minimumFractionDigits: d, maximumFractionDigits: d }).format(v);
export const kurs = v => nf(v, v < .1 ? 4 : v < 10 ? 3 : 2);
const tal = v => String(v).replace('.', ',');
export const proc = v => (v > 0 ? '+' : '') + nf(v, 1) + ' %';
export const lank = s => '/#aktie-' + s.replace(/[^A-Za-z0-9]/g, '-');

/* Under dagen. K = raden kurser, by = aktier per kortnamn. Bara aktier som har handlats i dag räknas. */
export function rorelser(K, by, syms, pct, now) {
  const idag = lokal(now).dag, ut = [];
  for (const s of syms) {
    const q = K.q?.[s], o = by[s]; if (!q || !o || q[1] == null || Math.abs(q[1]) < pct || lokal(q[2] * 1000).dag !== idag) continue;
    const t = `${o.n} ${q[1] > 0 ? 'stiger' : 'faller'} ${nf(Math.abs(q[1]), 1)} % i dag`;
    ut.push({ key: `r|${idag}|${s}`, s, titel: t, text: `Kursen är nu ${kurs(q[0])} ${q[3] || 'SEK'}.`, rad: `${o.n} ${proc(q[1])}`, vikt: Math.abs(q[1]) });
  }
  return ut.sort((a, b) => b.vikt - a.vikt);
}
export function malkurser(K, by, mal) {
  const ut = [];
  for (const m of mal || []) {
    const q = K.q?.[m?.s], o = by[m?.s]; if (!q || !o || m.nadd || !(m.v > 0) || (q[3] || 'SEK') !== o.cur) continue;
    if (m.d === 'over' ? q[0] < m.v : q[0] > m.v) continue;
    ut.push({ key: `m|${m.s}|${m.v}|${m.d}|${m.t}`, s: m.s, titel: `${o.n} har nått din målkurs`, text: `Kursen är ${kurs(q[0])} ${o.cur}. Du ville veta när den ${m.d === 'over' ? 'når upp till' : 'faller till'} ${tal(m.v)} ${o.cur}.`, rad: `${o.n} har nått din målkurs ${tal(m.v)} ${o.cur}` });
  }
  return ut;
}

/* Kvällen: algoritmer */
const pass = (o, q) => { const v = o[q.m]; return v == null || q.v === '' || q.v == null ? false : q.o === '>=' ? v >= +q.v : v <= +q.v; };
const inPool = (o, a) => (!a.mks?.length ? !o.x : a.mks.includes(o.mk) && (a.mks.length < 2 || !o.x)) && !a.exS?.includes(o.sec) && !a.exI?.includes(o.ind) && (!a.inv || !!o.inv);
export function traffar(S, a) {
  const need = Math.min(a.min ?? a.rules.length, a.rules.length), p = S.filter(o => inPool(o, a)).map(o => ({ o, r: 0, k: a.rules.filter(q => pass(o, q)).length })).filter(x => x.k >= need);
  if (a.rank) { for (const m of a.rank) [...p].sort((x, y) => (y.o[m] ?? -1e9) - (x.o[m] ?? -1e9)).forEach((x, i) => { x.r += i + 1; }); p.sort((x, y) => x.r - y.r); return new Set(p.slice(0, a.top || 40).map(x => x.o.s)); }
  return new Set(p.map(x => x.o.s));
}
export const okHus = x => (x && (x.list == null || Array.isArray(x.list)) && [3, 6, 12].includes(x.mo) ? { list: x.list ?? null, mo: x.mo } : { list: null, mo: 6 });
export function berika(S, HU, IV, hus) {
  const d = HU?.to ? new Date(HU.to.replace(/(....)(..)(..)/, '$1-$2-$3') + 'T12:00Z') : null; if (d) d.setUTCMonth(d.getUTCMonth() - hus.mo);
  const c = d ? d.toISOString().slice(0, 10).replace(/-/g, '') : '';
  return S.map(o => {
    const A = (HU?.r?.[o.s] || []).filter(x => (!hus.list || hus.list.includes(HU.h[x[0]][0])) && x[1] >= c), B = A.filter(x => x[2]), T = A.filter(x => x[10]), ht = T.length ? T.reduce((a, x) => a + x[10], 0) / T.length : null, iv = IV?.c?.[o.s];
    return { ...o, hn: HU?.to ? A.length : null, hk: B.length ? B.filter(x => x[2] === 'k').length / B.length * 100 : null, hu: ht ? (ht / o.px - 1) * 100 : null, ...(iv ? { sr: (1 - o.px / iv.c) * 100, sr5: iv.a5 } : {}) };
  });
}
const hash = t => { let h = 2166136261; for (let i = 0; i < t.length; i++) h = Math.imul(h ^ t.charCodeAt(i), 16777619); return (h >>> 0).toString(36); };
const version = (a, hus) => hash(JSON.stringify([a.rules, a.min, a.rank, a.top, a.mks, a.exS, a.exI, a.inv, a.rules.some(q => ['hn', 'hk', 'hu'].includes(q.m)) ? hus : 0]));
const VECKA = 7 * 86400e3;
// Jämför med förra kvällen. Nya aktier och nya eller ändrade algoritmer ger inget besked första kvällen.
export function algoritmer(S, algs, syms, hus, minne, now, stamp) {
  const by = Object.fromEntries(S.map(o => [o.s, o])), alg = {}, ver = {}, ut = [], sen = Object.fromEntries(Object.entries(minne.sen || {}).filter(([, t]) => now - t < VECKA));
  syms = syms.filter(s => by[s]); for (const s of syms) alg[s] = [];
  for (const a of algs) {
    ver[a.id] = version(a, hus); const M = traffar(S, a), samma = minne.ver?.[a.id] === ver[a.id];
    for (const s of syms) {
      const nu = M.has(s); if (nu) alg[s].push(a.id);
      const f = minne.alg?.[s]; if (!f || !samma || f.includes(a.id) === nu || sen[s + '|' + a.id]) continue;
      sen[s + '|' + a.id] = now; const n = by[s].n, t = nu ? `${n} passar nu ${a.name}` : `${n} passar inte längre ${a.name}`;
      ut.push({ key: `a|${s}|${a.id}|${stamp}`, s, titel: t, text: nu ? 'Aktien uppfyller nu algoritmens krav.' : 'Aktien uppfyller inte längre algoritmens krav.', rad: t });
    }
  }
  for (const s in minne.alg || {}) if (!alg[s] && !by[s]) alg[s] = minne.alg[s]; // aktien saknas i kväll: behåll det vi visste
  return { ut, alg, ver, sen };
}

/* Kvällen: aktiehusens råd. rad = [hus, datum, k/b/s, ord, tidigare ord, riktkurs, valuta, förra riktkursen] */
export function rad(HU, by, syms, hus, minne, stamp) {
  const ut = [], nytt = {}, g = HU?.to ? lokal(Date.parse(HU.to.replace(/(....)(..)(..)/, '$1-$2-$3') + 'T12:00Z') - 14 * 86400e3).dag.replace(/-/g, '') : '';
  for (const s of syms) {
    const o = by[s]; if (!o || !HU?.r) { if (minne?.[s]) nytt[s] = minne[s]; continue; }
    const R = HU.r[s] || [], id = x => `${HU.h[x[0]][0]}|${x[1]}|${x[2] || ''}|${x[5] || ''}`, f = minne?.[s]; nytt[s] = R.map(id); if (!f) continue;
    for (const x of R) {
      const H = HU.h[x[0]][0]; if (f.includes(id(x)) || x[1] < g || hus.list && !hus.list.includes(H)) continue;
      const v = x[6] || o.cur, nyR = x[4] && x[3] && x[4] !== x[3], nyK = x[5] && x[7] && x[5] !== x[7], ny = !f.some(k => k.startsWith(H + '|')) && (x[3] || x[5]); if (!nyR && !nyK && !ny) continue;
      const rk = x[5] ? `riktkurs ${tal(x[5])} ${v}${nyK ? ` (förut ${tal(x[7])})` : ''}` : '';
      const t = nyR ? `${H} ändrar råd för ${o.n} till ${x[3]}` : nyK ? `${H} ${x[5] > x[7] ? 'höjer' : 'sänker'} riktkursen för ${o.n}` : `${H} har ett nytt råd för ${o.n}`;
      const mer = nyR ? [`Förut ${x[4]}`, rk] : nyK ? [`Till ${tal(x[5])} ${v}, förut ${tal(x[7])}`, x[3] ? `rådet är ${x[3]}` : ''] : [x[3] ? `Rådet är ${x[3]}` : '', rk];
      const m = mer.filter(Boolean).join(', '); ut.push({ key: `h|${s}|${id(x)}`.slice(0, 290), s, titel: t, text: m[0].toUpperCase() + m.slice(1) + '.', rad: t + (nyR ? ` (förut ${x[4]})` : nyK ? ` till ${tal(x[5])} ${v} (förut ${tal(x[7])})` : '') });
    }
  }
  return { ut, rad: nytt };
}

/* Kvällen: rapporter. k = raden kalender: [nästa rapport, 1 om bokslut, 1 om bekräftad, förra rapporten, typisk rörelse]. ant = egna anteckningar */
export function rapporter(k, by, syms, ant, now) {
  const idag = lokal(now).dag, ut = [], d0 = Date.parse(idag + 'T12:00Z'), A = Array.isArray(ant) ? ant : [], dag = d => new Date(d + 'T12:00Z').toLocaleDateString('sv-SE', { timeZone: 'UTC', weekday: 'long', day: 'numeric', month: 'long' });
  for (const s of [...new Set([...syms, ...A.map(x => x?.s)])]) {
    const r = k?.[s], o = by[s]; if (!r || !o) continue; const n = r[0] ? Math.round((Date.parse(r[0] + 'T12:00Z') - d0) / 864e5) : -1;
    if (n >= 1 && n <= 3 && r[2]) {
      const t = `${o.n} rapporterar ${n === 1 ? 'i morgon' : 'på ' + dag(r[0])}`;
      ut.push({ key: `p|${s}|${r[0]}`, s, titel: t, text: r[4] != null ? `Aktien brukar röra sig ungefär ${nf(r[4], 1)} % den dagen, upp eller ner.` : 'Kursen kan röra sig mer än vanligt den dagen.', rad: t + (r[4] != null ? `, brukar röra sig ${nf(r[4], 1)} %` : '') });
    }
    const f = r[0] && r[0] <= idag ? r[0] : r[3], a = A.find(x => x?.s === s);
    if (a && f && f > (a.ok || a.t) && d0 - Date.parse(f + 'T12:00Z') <= 4 * 864e5) ut.push({ key: `e|${s}|${f}`, s, titel: `${o.n} har rapporterat`, text: 'Läs din anteckning. Stämmer det du skrev fortfarande?', rad: `${o.n} har rapporterat, läs din anteckning` });
  }
  return ut;
}

/* Fredag: veckobrev. D = detaljer per aktie med veckokurser, sista punkten är den här veckan. */
export function veckobrev(port, watch, by, D, fx, stamp) {
  const v = s => { const o = by[s], d = D[s]; if (!o || !(d?.p?.length > 1)) return null; const n = d.p.length, t = (d.t0 + (n - 1) * 604800) * 1000; if (Math.abs(stamp - t) > 8 * 86400e3 || !(d.p[n - 2] > 0)) return null; return { s, n: o.n, f: d.p[n - 2], w: (o.px / d.p[n - 2] - 1) * 100 }; };
  const P = (port || []).map(x => ({ x, r: v(x.s), k: by[x.s]?.cur === 'SEK' ? 1 : fx?.[by[x.s]?.cur] })).filter(z => z.r && z.k && z.x.q > 0), W = [...new Set(watch)].filter(s => !P.some(z => z.x.s === s)).map(v).filter(Boolean).sort((a, b) => Math.abs(b.w) - Math.abs(a.w)), rader = [];
  let titel = 'Veckan för dina bevakade aktier';
  if (P.length) {
    const nu = P.reduce((a, z) => a + z.x.q * z.k * by[z.x.s].px, 0), da = P.reduce((a, z) => a + z.x.q * z.k * z.r.f, 0), w = (nu / da - 1) * 100; titel = `${(port || []).some(x => x.s?.startsWith('f:')) ? 'Dina aktier' : new Set(P.map(z => z.x.k || 'min')).size > 1 ? 'Dina portföljer' : 'Din portfölj'} ${proc(w)} i veckan`;
    const L = [...new Map(P.map(z => [z.x.s, z.r])).values()].sort((a, b) => b.w - a.w); if (L.length > 1) rader.push(`Bäst: ${L[0].n} ${proc(L[0].w)}`, `Sämst: ${L.at(-1).n} ${proc(L.at(-1).w)}`); else rader.push(`${L[0].n} ${proc(L[0].w)}`);
  }
  if (W.length) rader.push(`${P.length ? 'Mest rörelse bland bevakade' : 'Mest rörelse'}: ${W.slice(0, 3).map(r => `${r.n} ${proc(r.w)}`).join(', ')}`);
  return rader.length ? { title: titel, body: rader.join('\n'), url: P.length ? '/#portfolj' : '/#bevakning', tag: 'vecka' } : null;
}

export function slaIhop(L, tag) {
  if (!L.length) return null; const en = new Set(L.map(x => x.s)).size === 1;
  if (L.length === 1) return { title: L[0].titel, body: L[0].text, url: lank(L[0].s), tag };
  return { title: tag === 'kvall' ? `${L.length} nyheter om dina aktier` : `${L.length} händelser bland dina aktier`, body: L.slice(0, 6).map(x => x.rad).join('\n') + (L.length > 6 ? `\noch ${L.length - 6} till` : ''), url: en ? lank(L[0].s) : '/#installningar', tag };
}
