-- Aktuella kurser varje kvart på vardagar, via pg_cron och funktionen aktie-kurs.
-- Funktionen avgör själv om börsen är öppen, så tiderna (UTC) täcker både sommar- och vintertid.
insert into public.aktie_data(name, data, updated_at) values ('kurser', '{}'::jsonb, '2000-01-01') on conflict (name) do nothing;

-- Slumpad nyckel som bara finns i databasens valv
do $$ begin
  if not exists (select 1 from vault.secrets where name = 'aktie_cron') then
    perform vault.create_secret(encode(extensions.gen_random_bytes(32), 'hex'), 'aktie_cron', 'Aktieanalys: schemat får anropa aktie-kurs');
  end if;
end $$;

create or replace function public.aktie_cron_ok(k text) returns boolean
language sql stable security definer set search_path = '' as $$
  select coalesce(length(k) = 64 and exists (select 1 from vault.decrypted_secrets where name = 'aktie_cron' and decrypted_secret = k), false)
$$;
revoke all on function public.aktie_cron_ok(text) from public, anon, authenticated;
grant execute on function public.aktie_cron_ok(text) to service_role;

create or replace function public.aktie_hamta_kurser() returns bigint
language sql security definer set search_path = '' as $$
  select net.http_post(
    url := 'https://qgwhualdscphhwvfwvbd.supabase.co/functions/v1/aktie-kurs',
    headers := jsonb_build_object('Content-Type', 'application/json', 'x-aktie-cron', (select decrypted_secret from vault.decrypted_secrets where name = 'aktie_cron')),
    body := '{"alla":true}'::jsonb,
    timeout_milliseconds := 30000)
$$;
revoke all on function public.aktie_hamta_kurser() from public, anon, authenticated, service_role;

select cron.schedule('aktie-kurser', '*/15 7-16 * * 1-5', $$select public.aktie_hamta_kurser()$$);
