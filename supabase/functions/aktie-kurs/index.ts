// Aktieanalys: hämtar aktuell kurs för en aktie. Bara konton i aktie_access.
// Nasdaq och First North: Yahoo. NGM och Spotlight: Avanzas öppna lista, eftersom Yahoos kurser där kan vara månader gamla.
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
const LISTA: Record<string, string[]> = { ngm: ['se.nsme', 'se.xngm'], spot: ['se.xsat'] };
async function avanza(s: string, mk: string): Promise<Kurs | null> {
  for (const v of LISTA[mk]) for (let f = 0, n = 1; f < n && f < 500; f += 100) {
    const j = await get('https://www.avanza.se/_api/market-stock-filter/stocks', { method: 'POST', headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ filter: { sectors: [], marketPlaces: [v] }, offset: f, limit: 100, sortBy: { field: 'name', order: 'asc' } }) });
    n = j.totalNumberOfOrderbooks;
    // samma omskrivning av kortnamnet som i pipeline/build.py
    const r = j.stocks.find((x: { shortName: string }) => x.shortName.trim().replaceAll(' ', '-').replaceAll('.', '-') + '.ST' === s);
    if (r) return r.lastPrice > 0 ? { px: r.lastPrice, d1: r.oneDayChangePercent == null ? null : r.oneDayChangePercent * 100, t: Math.floor(r.lastPriceUpdated / 1000) } : null;
  }
  return null;
}

Deno.serve(async (req) => {
  if (req.method === 'OPTIONS') return new Response(null, { headers: CORS });
  if (req.method !== 'POST') return out({ error: 'metod' }, 405);
  const { data: { user } } = await sb.auth.getUser((req.headers.get('authorization') || '').replace(/^Bearer /, ''));
  if (!user) return out({ error: 'nekad' }, 401);
  const { data: ok } = await sb.from('aktie_access').select('user_id').eq('user_id', user.id).maybeSingle();
  if (!ok) return out({ error: 'nekad' }, 403);
  let s = '', mk = ''; try { ({ s, mk } = await req.json()); } catch { /* tomt */ }
  if (typeof s !== 'string' || !/^[A-Z0-9-]{1,24}\.ST$/.test(s)) return out({ error: 'aktie' }, 400);
  try {
    const k = Object.hasOwn(LISTA, mk) ? await avanza(s, mk) : await yahoo(s);
    return k ? out(k) : out({ error: 'saknas' }, 404);
  } catch (e) { console.error(String(e)); return out({ error: 'källan svarar inte' }, 502); }
});
