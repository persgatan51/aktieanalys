// Aktieanalys: tar emot dagens siffror från GitHub Actions. Avsändaren bevisas med GitHubs OIDC-token,
// så inga nycklar behöver sparas. Bara huvudgrenen i det egna repot får läsa och skriva.
import { createClient } from 'npm:@supabase/supabase-js@2';
import { createRemoteJWKSet, jwtVerify } from 'npm:jose@5';

const REPO = 'persgatan51/aktieanalys';
const NAMES = new Set(['stocks', 'markets', 'meta', 'houses', 'inv', 'detail-large', 'detail-mid', 'detail-small', 'detail-fn', 'algoritmer', 'linjer', 'nyheter', 'fonder', 'ppm', 'fond-p', 'kalender', 'besked', 'reaktion-large', 'reaktion-mid', 'reaktion-small', 'reaktion-fn', ...Array.from({ length: 8 }, (_, i) => 'fond-' + i)]);
const JWKS = createRemoteJWKSet(new URL('https://token.actions.githubusercontent.com/.well-known/jwks'));
const sb = createClient(Deno.env.get('SUPABASE_URL')!, Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!);
const out = (b: unknown, status = 200) => new Response(JSON.stringify(b), { status, headers: { 'Content-Type': 'application/json' } });

Deno.serve(async (req) => {
  try {
    const { payload: p } = await jwtVerify((req.headers.get('authorization') || '').replace(/^Bearer /, ''), JWKS,
      { issuer: 'https://token.actions.githubusercontent.com', audience: 'aktie-ingest', algorithms: ['RS256'] });
    if (p.repository !== REPO || p.ref !== 'refs/heads/main' || !['schedule', 'workflow_dispatch', 'push'].includes(String(p.event_name))) throw 0;
  } catch { return out({ error: 'nekad' }, 401); }
  if (req.method === 'GET') {
    const { data, error } = await sb.from('aktie_data').select('name,data');
    return error ? out({ error: error.message }, 500) : out({ files: Object.fromEntries(data.map((r) => [r.name, r.data])) });
  }
  if (req.method !== 'POST') return out({ error: 'metod' }, 405);
  let files: Record<string, unknown>;
  try { files = (await req.json()).files; } catch { return out({ error: 'format' }, 400); }
  const names = Object.keys(files || {});
  if (!names.length || names.some((n) => !NAMES.has(n) || typeof files[n] !== 'object' || !files[n])) return out({ error: 'filer' }, 400);
  const updated_at = new Date().toISOString();
  // Ett enda anrop: antingen byts alla filer eller ingen.
  const { error } = await sb.from('aktie_data').upsert(names.map((name) => ({ name, data: files[name], updated_at })));
  return error ? out({ error: error.message }, 500) : out({ sparade: names.length, updated_at });
});
