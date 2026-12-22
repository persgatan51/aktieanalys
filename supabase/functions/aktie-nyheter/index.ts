// Aktieanalys: dagens nyheter från bolagen, från Nasdaqs öppna flöde. Körs av schemat aktie-nyheter (pg_cron) två gånger i timmen på vardagar.
// Sparar raden 'nyheter-nu' i aktie_data: { at, n: { aktie: [nyheter de senaste dagarna] } }. Äldre nyheter ligger i detail-*, från kvällens hämtning.
import { createClient } from 'npm:@supabase/supabase-js@2';
import { fordela, MARKNADER, rensa, sida } from './logik.js';

const sb = createClient(Deno.env.get('SUPABASE_URL')!, Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!, { auth: { persistSession: false } });
const out = (b: unknown, status = 200) => new Response(JSON.stringify(b), { status, headers: { 'Content-Type': 'application/json' } });
type Nytt = Record<string, [string, ...unknown[]][]>;

Deno.serve(async (req) => {
  if (req.method !== 'POST') return out({ error: 'metod' }, 405);
  const { data: ja } = await sb.rpc('aktie_cron_ok', { k: req.headers.get('x-aktie-cron') || '' }); if (ja !== true) return out({ error: 'nekad' }, 401);
  try {
    const { data, error } = await sb.from('aktie_data').select('name,data').in('name', ['nyheter', 'nyheter-nu']); if (error) throw error;
    const rad = Object.fromEntries(data.map((r) => [r.name, r.data])), namn = rad.nyheter?.namn; if (!namn) return out({ vantar: 'kopplingen mellan bolag och aktie saknas' });
    const ny = fordela((await Promise.all(MARKNADER.map((m) => sida(m, 0, 100)))).flat(), namn) as Nytt, gammal = (rad['nyheter-nu']?.n || {}) as Nytt;
    const grans = new Date(Date.now() - 4 * 864e5).toISOString().slice(0, 10), n: Nytt = {};
    for (const s of new Set([...Object.keys(gammal), ...Object.keys(ny)])) { const l = (rensa([...(ny[s] || []), ...(gammal[s] || [])]) as Nytt[string]).filter((x) => x[0] >= grans).slice(0, 8); if (l.length) n[s] = l; }
    const at = Date.now(), { error: e2 } = await sb.from('aktie_data').upsert({ name: 'nyheter-nu', data: { at, n }, updated_at: new Date(at).toISOString() }); if (e2) throw e2;
    return out({ at, aktier: Object.keys(n).length });
  } catch (e) { console.error(String(e)); return out({ error: 'nyheter' }, 502); }
});
