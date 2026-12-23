-- Supabase startar kvällens hämtning hos GitHub (uppdatera.yml), eftersom GitHubs eget schema inte är pålitligt.
-- Nyckeln läggs in i valvet av användaren med namnet aktie_github: en "fine-grained token" för bara det här repot, med Actions: read and write.
-- Startar inget om kvällens siffror redan finns eller om nyckeln saknas. Tiderna är UTC, samma som reservtiderna i uppdatera.yml.
create or replace function public.aktie_starta_hamtning() returns bigint
language sql security definer set search_path = '' as $$
  select net.http_post(
    url := 'https://api.github.com/repos/persgatan51/aktieanalys/actions/workflows/uppdatera.yml/dispatches',
    headers := jsonb_build_object('Content-Type', 'application/json', 'Accept', 'application/vnd.github+json', 'X-GitHub-Api-Version', '2022-11-28', 'User-Agent', 'aktieanalys', 'Authorization', 'Bearer ' || trim(k.decrypted_secret)),
    body := '{"ref":"main"}'::jsonb,
    timeout_milliseconds := 20000)
  from vault.decrypted_secrets k
  where k.name = 'aktie_github'
    and not exists (select 1 from public.aktie_data where name = 'stocks' and updated_at >= date_trunc('day', now() at time zone 'utc') at time zone 'utc' + interval '17 hours')
$$;
revoke all on function public.aktie_starta_hamtning() from public, anon, authenticated, service_role;
select cron.schedule('aktie-kvall', '23 18 * * 1-5', $$select public.aktie_starta_hamtning()$$);
select cron.schedule('aktie-kvall-reserv', '11,58 20 * * 1-5', $$select public.aktie_starta_hamtning()$$);
