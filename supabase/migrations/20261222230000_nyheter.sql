-- Bolagens nyheter två gånger i timmen på vardagar, via pg_cron och funktionen aktie-nyheter. Tiderna är UTC.
create or replace function public.aktie_hamta_nyheter() returns bigint
language sql security definer set search_path = '' as $$
  select net.http_post(
    url := 'https://qgwhualdscphhwvfwvbd.supabase.co/functions/v1/aktie-nyheter',
    headers := jsonb_build_object('Content-Type', 'application/json', 'x-aktie-cron', (select decrypted_secret from vault.decrypted_secrets where name = 'aktie_cron')),
    body := '{}'::jsonb,
    timeout_milliseconds := 60000)
$$;
revoke all on function public.aktie_hamta_nyheter() from public, anon, authenticated, service_role;
select cron.schedule('aktie-nyheter', '11,41 5-20 * * 1-5', $$select public.aktie_hamta_nyheter()$$);
