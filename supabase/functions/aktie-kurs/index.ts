// Aktieanalys: aktuella kurser. Bara konton i aktie_access.
// { s }: en aktie, från Yahoo. { alla: true }: alla aktier, från Avanzas öppna lista, högst en hämtning i kvarten när börsen är öppen.
// Schemat (pg_cron, aktie-kurser) anropar { alla: true } varje kvart med nyckeln i x-aktie-cron.
import { createClient } from 'npm:@supabase/supabase-js@2';

const sb = createClient(Deno.env.get('SUPABASE_URL')!, Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!, { auth: { persistSession: false } });
const CORS = { 'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': 'authorization, apikey, content-type, x-client-info', 'Access-Control-Allow-Methods': 'POST, OPTIONS' };
const out = (b: unknown, status = 200) => new Response(JSON.stringify(b), { status, headers: { ...CORS, 'Content-Type': 'application/json' } });
const UA = { 'User-Agent': 'Mozilla/5.0' };
const get = async (url: string, init: RequestInit = {}) => {
  const r = await fetch(url, { ...init, headers: { ...UA, ...(init.headers || {}) }, signal: AbortSignal.timeout(8000) });
  if (!r.ok) throw new Error(new URL(url).host + ' ' + r.status);
  return r.json();
};
type Kurs = { px: number; d1: number | null; t: number };

async function yahoo(s: string): Promise<Kurs | null> {
  let j; const p = `/v8/finance/chart/${s}?interval=1d&range=1d`;
  try { j = await get('https://query1.finance.yahoo.com' + p); } catch { j = await get('https://query2.finance.yahoo.com' + p); }
  const m = j.chart?.result?.[0]?.meta; if (!(m?.regularMarketPrice > 0)) return null;
  const c = m.chartPreviousClose;
  return { px: m.regularMarketPrice, d1: m.regularMarketChangePercent ?? (c > 0 ? (m.regularMarketPrice / c - 1) * 100 : null), t: m.regularMarketTime };
}

/* Alla kurser. Sparas i raden 'kurser' i aktie_data: { at, max, q: { aktie: [kurs, dagens ändring i procent, tid, valuta om inte SEK] } } */
// Schemat går varje kvart. 14 minuter gör att nästa körning inte hoppas över när förra blev klar några sekunder senare.
const KVART = 14 * 60e3, DYGN = 86400e3, OPPNAR = 9 * 60 + 2, STANGER = 17 * 60 + 45;
// samma namn som AL i pipeline/namn.py
const AL: Record<string, string> = { 'ABBNz.ST': 'ABB.ST', 'AZNl.ST': 'AZN.ST', 'ERIBR.ST': 'ERIC-B.ST', 'SAMPO-DKK.ST': 'SAMPO-SEK.ST', 'SSABAH.ST': 'SSAB-A.ST', 'SSABBH.ST': 'SSAB-B.ST', 'TIETO.ST': 'TIETOS.ST', 'BOOZT-DKK.ST': 'BOOZT.ST', 'NDA-DK.ST': 'NDA-SE.ST' };
type Alla = { at?: number; max?: number; q?: Record<string, [number, number | null, number, string?]> };

export function behovs(now: number, kurser: Alla, kvall: number): boolean {
  const p = Object.fromEntries(new Intl.DateTimeFormat('en-GB', { timeZone: 'Europe/Stockholm', weekday: 'short', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).formatToParts(new Date(now)).map((x) => [x.type, x.value]));
  const min = +p.hour * 60 + +p.minute, dag = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].indexOf(p.weekday), at = kurser.at || 0;
  const vardag = dag > 0 && dag < 6, midnatt = now - min * 60e3;
  if (vardag && min >= OPPNAR && min < STANGER) {
    if (at > midnatt + 9.75 * 3600e3 && (kurser.max || 0) < midnatt) return false; // ingen handel i dag: helgdag
    return now - at >= KVART;
  }
  // stängt: hämta bara om senaste stängningen saknas
  let t = midnatt + STANGER * 60e3, d = dag;
  while (t > now || d === 0 || d === 6) { t -= DYGN; d = (d + 6) % 7; }
  return Math.max(at, kvall) < t;
}
async function hamta(): Promise<Alla> {
  const q: Alla['q'] = {}; let max = 0;
  await Promise.all(['se.xsto.large cap stockholm', 'se.xsto.mid cap stockholm', 'se.xsto.small cap stockholm', 'se.fnse'].map(async (v) => {
    for (let f = 0, n = 1; f < n && f < 1000; f += 100) {
      const j = await get('https://www.avanza.se/_api/market-stock-filter/stocks', { method: 'POST', headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ filter: { sectors: [], marketPlaces: [v] }, offset: f, limit: 100, sortBy: { field: 'name', order: 'asc' } }) });
      n = j.totalNumberOfOrderbooks;
      for (const r of j.stocks) {
        if (!(r.lastPrice > 0)) continue;
        const k = r.shortName.trim().replaceAll(' ', '-').replaceAll('.', '-') + '.ST', t = Math.floor((r.lastPriceUpdated || 0) / 1000);
        q[AL[k] || k] = [r.lastPrice, r.oneDayChangePercent == null ? null : Math.round(r.oneDayChangePercent * 1e4) / 100, t, ...(r.currency === 'SEK' ? [] : [r.currency])] as [number, number | null, number, string?];
        if (t * 1000 > max) max = t * 1000;
      }
    }
  }));
  if (Object.keys(q).length < 600) throw new Error('för få kurser: ' + Object.keys(q).length);
  return { at: Date.now(), max, q };
}
async function alla(): Promise<Alla & { fel?: boolean }> {
  const { data, error } = await sb.from('aktie_data').select('name,updated_at').in('name', ['kurser', 'stocks']); if (error) throw error;
  const { data: rad, error: e2 } = await sb.from('aktie_data').select('data').eq('name', 'kurser').single(); if (e2) throw e2;
  const gamla = rad.data as Alla, now = Date.now(), kvall = Date.parse(data.find((x) => x.name === 'stocks')?.updated_at || '') || 0;
  if (!behovs(now, gamla, kvall)) return gamla;
  // bara en hämtning åt gången, och minst en minut mellan försök
  const { data: min } = await sb.from('aktie_data').update({ updated_at: new Date(now).toISOString() }).eq('name', 'kurser').lt('updated_at', new Date(now - 60e3).toISOString()).select('name');
  if (!min?.length) return gamla;
  try {
    const nya = await hamta();
    const { error: e3 } = await sb.from('aktie_data').update({ data: nya, updated_at: new Date().toISOString() }).eq('name', 'kurser'); if (e3) throw e3;
    return nya;
  } catch (e) { console.error(String(e)); return { ...gamla, fel: true }; }
}

Deno.serve(async (req) => {
  if (req.method === 'OPTIONS') return new Response(null, { headers: CORS });
  if (req.method !== 'POST') return out({ error: 'metod' }, 405);
  const nyckel = req.headers.get('x-aktie-cron');
  if (nyckel) { // schemat i databasen, se aktie_hamta_kurser()
    const { data: ja } = await sb.rpc('aktie_cron_ok', { k: nyckel }); if (ja !== true) return out({ error: 'nekad' }, 401);
    try { const k = await alla(); return out({ at: k.at ?? null, antal: Object.keys(k.q || {}).length, fel: k.fel === true }); } catch (e) { console.error(String(e)); return out({ error: 'kurser' }, 502); }
  }
  const { data: { user } } = await sb.auth.getUser((req.headers.get('authorization') || '').replace(/^Bearer /, ''));
  if (!user) return out({ error: 'nekad' }, 401);
  const { data: ok } = await sb.from('aktie_access').select('user_id').eq('user_id', user.id).maybeSingle();
  if (!ok) return out({ error: 'nekad' }, 403);
  let s = '', a = false; try { ({ s, alla: a } = await req.json()); } catch { /* tomt */ }
  if (a === true) { try { return out(await alla()); } catch (e) { console.error(String(e)); return out({ error: 'kurser' }, 502); } }
  if (typeof s !== 'string' || !/^[A-Z0-9-]{1,24}\.ST$/.test(s)) return out({ error: 'aktie' }, 400);
  try {
    const k = await yahoo(s);
    return k ? out(k) : out({ error: 'saknas' }, 404);
  } catch (e) { console.error(String(e)); return out({ error: 'källan svarar inte' }, 502); }
});
