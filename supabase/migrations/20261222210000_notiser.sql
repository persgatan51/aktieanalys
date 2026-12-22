-- Notiser: en rad per telefon, minne per användare och en logg så att samma notis aldrig skickas två gånger.
create table public.aktie_push (
  endpoint text primary key check (endpoint like 'https://%' and length(endpoint) < 1000),
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  p256dh text not null check (length(p256dh) < 200),
  auth text not null check (length(auth) < 100),
  created_at timestamptz not null default now()
);
create index on public.aktie_push(user_id);
create table public.aktie_notis_minne (
  user_id uuid primary key references auth.users(id) on delete cascade,
  data jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default now()
);
create table public.aktie_notis_logg (
  user_id uuid not null references auth.users(id) on delete cascade,
  nyckel text not null check (length(nyckel) < 300),
  skapad timestamptz not null default now(),
  primary key (user_id, nyckel)
);
alter table public.aktie_push enable row level security;
alter table public.aktie_notis_minne enable row level security;
alter table public.aktie_notis_logg enable row level security;
create policy "aktie own push" on public.aktie_push for all to authenticated
  using (user_id = (select auth.uid()) and exists (select 1 from public.aktie_access a where a.user_id = (select auth.uid())))
  with check (user_id = (select auth.uid()) and exists (select 1 from public.aktie_access a where a.user_id = (select auth.uid())));
revoke all on public.aktie_push, public.aktie_notis_minne, public.aktie_notis_logg from anon, authenticated;
grant select, insert, update, delete on public.aktie_push to authenticated;
grant all on public.aktie_push, public.aktie_notis_minne, public.aktie_notis_logg to service_role;

-- Nyckelparet för web push skapas av funktionen första gången och ligger sedan i valvet
create or replace function public.aktie_vapid(ny jsonb default null) returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
  perform pg_advisory_xact_lock(hashtext('aktie_vapid'));
  if ny is not null and not exists (select 1 from vault.secrets where name = 'aktie_vapid') then
    perform vault.create_secret(ny::text, 'aktie_vapid', 'Aktieanalys: nycklar för notiser');
  end if;
  return (select decrypted_secret::jsonb from vault.decrypted_secrets where name = 'aktie_vapid');
end $$;
revoke all on function public.aktie_vapid(jsonb) from public, anon, authenticated;
grant execute on function public.aktie_vapid(jsonb) to service_role;

create or replace function public.aktie_kor_notiser() returns bigint
language sql security definer set search_path = '' as $$
  select net.http_post(
    url := 'https://qgwhualdscphhwvfwvbd.supabase.co/functions/v1/aktie-notis',
    headers := jsonb_build_object('Content-Type', 'application/json', 'x-aktie-cron', (select decrypted_secret from vault.decrypted_secrets where name = 'aktie_cron')),
    body := '{}'::jsonb,
    timeout_milliseconds := 60000)
$$;
revoke all on function public.aktie_kor_notiser() from public, anon, authenticated, service_role;

-- Tre minuter efter varje kurshämtning, och på kvällen tills siffrorna har kommit. Funktionen avgör vad som ska skickas.
select cron.schedule('aktie-notiser', '3-59/15 6-21 * * 1-5', $$select public.aktie_kor_notiser()$$);
select cron.schedule('aktie-notis-stada', '40 3 * * 0', $$delete from public.aktie_notis_logg where skapad < now() - interval '60 days'$$);
