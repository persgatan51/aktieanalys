-- Aktieanalys: egna tabeller med prefixet aktie_. Rör inga andra appars tabeller.
create table public.aktie_access (
  user_id uuid primary key references auth.users(id) on delete cascade,
  created_at timestamptz not null default now()
);
create table public.aktie_docs (
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  id text not null check (length(id) between 1 and 80),
  data jsonb not null check (pg_column_size(data) < 200000),
  updated_at timestamptz not null default now(),
  primary key (user_id, id)
);
create table public.aktie_data (
  name text primary key check (length(name) between 1 and 40),
  data jsonb not null,
  updated_at timestamptz not null default now()
);
alter table public.aktie_access enable row level security;
alter table public.aktie_docs enable row level security;
alter table public.aktie_data enable row level security;
create policy "aktie own access" on public.aktie_access for select to authenticated
  using (user_id = (select auth.uid()));
create policy "aktie own docs" on public.aktie_docs for all to authenticated
  using (user_id = (select auth.uid()) and exists (select 1 from public.aktie_access a where a.user_id = (select auth.uid())))
  with check (user_id = (select auth.uid()) and exists (select 1 from public.aktie_access a where a.user_id = (select auth.uid())));
create policy "aktie read data" on public.aktie_data for select to authenticated
  using (exists (select 1 from public.aktie_access a where a.user_id = (select auth.uid())));
revoke all on public.aktie_access, public.aktie_docs, public.aktie_data from anon, authenticated;
grant select on public.aktie_access, public.aktie_data to authenticated;
grant select, insert, update, delete on public.aktie_docs to authenticated;
grant all on public.aktie_access, public.aktie_docs, public.aktie_data to service_role;
