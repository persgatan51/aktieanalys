// Aktieanalys: skickar notiser (web push). Schemat aktie-notiser anropar med nyckeln i x-aktie-cron.
// Inloggade anropar { nyckel: true } för den publika nyckeln och { test: true } för en testnotis.
import { createClient } from 'npm:@supabase/supabase-js@2';
import webpush from 'npm:web-push@3.6.7';
import * as L from './logik.js';

const sb = createClient(Deno.env.get('SUPABASE_URL')!, Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!, { auth: { persistSession: false } });
const CORS = { 'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': 'authorization, apikey, content-type, x-client-info', 'Access-Control-Allow-Methods': 'POST, OPTIONS' };
const out = (b: unknown, status = 200) => new Response(JSON.stringify(b), { status, headers: { ...CORS, 'Content-Type': 'application/json' } });
const must = <T>({ data, error }: { data: T; error: unknown }) => { if (error) throw error; return data; };
// deno-lint-ignore no-explicit-any
type Any = any;
const RESERV = new Set(['watch', 'skola', 'port', 'hus', 'notiser', 'mal', 'senaste', 'varde', 'pension', 'anteckning']);
const TILLATNA = /(^|\.)(googleapis\.com|mozilla\.com|windows\.com|push\.apple\.com)$/;

async function vapid() {
  let v = must(await sb.rpc('aktie_vapid')) as Any;
  if (!v) v = must(await sb.rpc('aktie_vapid', { ny: webpush.generateVAPIDKeys() }));
  return v as { publicKey: string; privateKey: string };
}
async function skicka(uid: string, msg: Any) {
  const v = await vapid(); webpush.setVapidDetails('https://aktieanalys-nine.vercel.app', v.publicKey, v.privateKey);
  let n = 0;
  for (const s of must(await sb.from('aktie_push').select('endpoint,p256dh,auth').eq('user_id', uid)) as Any[]) {
    if (!TILLATNA.test(new URL(s.endpoint).hostname)) continue;
    try { await webpush.sendNotification({ endpoint: s.endpoint, keys: { p256dh: s.p256dh, auth: s.auth } }, JSON.stringify(msg), { TTL: 6 * 3600, urgency: 'high' }); n++; }
    catch (e) { const c = (e as Any).statusCode; if (c === 404 || c === 410) await sb.from('aktie_push').delete().eq('endpoint', s.endpoint); else console.error('push', c, (e as Error).message); }
  }
  return n;
}
const doc = async (user_id: string, id: string, data: unknown) => must(await sb.from('aktie_docs').upsert({ user_id, id, data, updated_at: new Date().toISOString() }));

async function kor(now: number) {
  const nu = L.lokal(now); if (nu.min < 8 * 60 || nu.min >= 22 * 60) return { vila: true };
  const subs = must(await sb.from('aktie_push').select('user_id')) as Any[], tillgang = new Set((must(await sb.from('aktie_access').select('user_id')) as Any[]).map((x) => x.user_id));
  const U = [...new Set(subs.map((x) => x.user_id))].filter((u) => tillgang.has(u)); if (!U.length) return { telefoner: 0 };
  const fil = new Map<string, Promise<Any>>(), las = (n: string) => { if (!fil.has(n)) fil.set(n, (async () => (must(await sb.from('aktie_data').select('data').eq('name', n).maybeSingle()) as Any)?.data)()); return fil.get(n)!; };
  const st = (must(await sb.from('aktie_data').select('updated_at').eq('name', 'stocks').single()) as Any).updated_at, stamp = Date.parse(st), sl = L.lokal(stamp);
  const K = (await las('kurser')) || {}, dagtid = K.at > now - 20 * 60e3 && L.lokal(K.max || 0).dag === nu.dag, res: Any[] = [];
  for (const u of U) {
    try {
      const minne = (must(await sb.from('aktie_notis_minne').select('data').eq('user_id', u).maybeSingle()) as Any)?.data || {};
      const kvall = sl.min >= 17 * 60 + 30 && minne.kvall !== st; if (!dagtid && !kvall) continue;
      const D = Object.fromEntries((must(await sb.from('aktie_docs').select('id,data').eq('user_id', u)) as Any[]).map((r) => [r.id, r.data])), ins = L.inst(D.notiser);
      const S = (await las('stocks')) as Any[], by = Object.fromEntries(S.map((o) => [o.s, o])), watch = (D.watch?.list || []) as string[], port = (D.port?.list || []) as Any[], syms = [...new Set([...watch, ...port.map((x) => x.s)])];
      const msgs: Any[] = [];
      const nya = async (items: Any[]) => { if (!items.length) return []; const r = must(await sb.from('aktie_notis_logg').upsert(items.map((x) => ({ user_id: u, nyckel: x.key })), { onConflict: 'user_id,nyckel', ignoreDuplicates: true }).select('nyckel')) as Any[], ok = new Set(r.map((x) => x.nyckel)); return items.filter((x) => ok.has(x.key)); };
      if (dagtid) {
        const m = ins.mal ? L.malkurser(K, by, D.mal?.list) : [], items = await nya([...m, ...(ins.rorelse ? L.rorelser(K, by, syms, ins.pct, now) : [])]);
        if (m.length) { const nadd = new Set(m.map((x: Any) => x.key)), f = must(await sb.from('aktie_docs').select('data').eq('user_id', u).eq('id', 'mal').maybeSingle()) as Any; await doc(u, 'mal', { list: (f?.data?.list || []).map((x: Any) => nadd.has(`m|${x.s}|${x.v}|${x.d}|${x.t}`) ? { ...x, nadd: now } : x) }); }
        msgs.push(L.slaIhop(items, 'dag-' + now));
      }
      if (kvall) {
        const [HU, IV, X, meta, kal] = await Promise.all(['houses', 'inv', 'algoritmer', 'meta', 'kalender'].map(las)), hus = L.okHus(D.hus);
        const egna = Object.entries(D).filter(([id]) => !RESERV.has(id)).flatMap(([, d]: Any) => { try { const a = JSON.parse(d.json); return typeof a.id === 'string' && Array.isArray(a.rules) && a.rules.length ? [a] : []; } catch { return []; } });
        const A = X ? L.algoritmer(L.berika(S, HU, IV, hus), [...X, ...egna], syms, hus, minne, now, st) : { ut: [], alg: minne.alg, ver: minne.ver, sen: minne.sen }, R = L.rad(HU, by, syms, hus, minne.rad, st);
        must(await sb.from('aktie_notis_minne').upsert({ user_id: u, data: { kvall: st, alg: A.alg, ver: A.ver, sen: A.sen, rad: R.rad }, updated_at: new Date().toISOString() }));
        msgs.push(L.slaIhop(await nya([...(ins.algoritm ? A.ut : []), ...(ins.rad ? R.ut : []), ...(ins.rapport ? L.rapporter(kal?.k, by, syms, D.anteckning?.list, now) : [])]), 'kvall'));
        if (ins.vecka && sl.vd === 'Fri' && (await nya([{ key: 'v|' + sl.dag }])).length) {
          const DD: Any = {}; for (const m of new Set(syms.map((s) => by[s]?.mk).filter(Boolean))) for (const d of (await las('detail-' + m)) || []) if (syms.includes(d.s)) DD[d.s] = d;
          msgs.push(L.veckobrev(port, watch, by, DD, meta?.fx, stamp));
        }
      }
      const M = msgs.filter(Boolean); let n = 0; for (const m of M) n += await skicka(u, m);
      if (M.length) { const f = must(await sb.from('aktie_docs').select('data').eq('user_id', u).eq('id', 'senaste').maybeSingle()) as Any; await doc(u, 'senaste', { list: [...M.map((m) => ({ t: now, titel: m.title, text: m.body, url: m.url })), ...(f?.data?.list || [])].slice(0, 20) }); }
      res.push({ notiser: M.length, skickade: n, kvall });
    } catch (e) { console.error(e); res.push({ fel: true }); }
  }
  return { telefoner: subs.length, dagtid, res };
}

Deno.serve(async (req) => {
  if (req.method === 'OPTIONS') return new Response(null, { headers: CORS });
  if (req.method !== 'POST') return out({ error: 'metod' }, 405);
  try {
    const k = req.headers.get('x-aktie-cron');
    if (k) { if (must(await sb.rpc('aktie_cron_ok', { k })) !== true) return out({ error: 'nekad' }, 401); return out(await kor(Date.now())); }
    const { data: { user } } = await sb.auth.getUser((req.headers.get('authorization') || '').replace(/^Bearer /, '')); if (!user) return out({ error: 'nekad' }, 401);
    if (!must(await sb.from('aktie_access').select('user_id').eq('user_id', user.id).maybeSingle())) return out({ error: 'nekad' }, 403);
    const b = await req.json().catch(() => ({}));
    if (b.nyckel) return out({ publik: (await vapid()).publicKey });
    if (b.test) return out({ skickade: await skicka(user.id, { title: 'Aktieanalys', body: 'Notiserna fungerar på den här telefonen.', url: '/#installningar', tag: 'test' }) });
    return out({ error: 'format' }, 400);
  } catch (e) { console.error(e); return out({ error: 'fel' }, 500); }
});
