-- Sparar portföljernas värde varje vardagskväll i aktie_docs, raden "varde": {list: [[dag, värde, betalat, {portfölj: [värde, betalat]}], …]}.
-- Fonder (s = f:<id>) räknas med fondkursen i raden fonder.
-- Bara dagar då börsen har handlat. Räknar som calcP() i app.js: antal × kurs × växelkurs. Aktier utan kurs eller växelkurs räknas inte med.
create or replace function public.aktie_spara_varde() returns integer
language plpgsql security definer set search_path = '' as $$
declare
  dag text := to_char(now() at time zone 'Europe/Stockholm', 'YYYY-MM-DD');
  k jsonb; fx jsonb; fo jsonb; n integer := 0; r record;
begin
  select data into k from public.aktie_data where name = 'kurser';
  if k is null or coalesce(to_char(to_timestamp((k->>'max')::numeric / 1000) at time zone 'Europe/Stockholm', 'YYYY-MM-DD'), '') <> dag then return 0; end if;
  select data->'fx' into fx from public.aktie_data where name = 'meta';
  select data into fo from public.aktie_data where name = 'fonder';
  fx := coalesce(fo->'fx', '{}'::jsonb) || coalesce(fx, '{}'::jsonb);
  for r in
    with innehav as (
      select d.user_id, x->>'s' s, coalesce(x->>'k', 'min') pf,
        case when jsonb_typeof(x->'q') = 'number' then (x->>'q')::numeric end q,
        case when jsonb_typeof(x->'p') = 'number' then (x->>'p')::numeric end p
      from public.aktie_docs d
      join public.aktie_access a on a.user_id = d.user_id
      cross join lateral jsonb_array_elements(case when jsonb_typeof(d.data->'list') = 'array' then d.data->'list' else '[]'::jsonb end) x
      where d.id = 'port'
    ), aktier as (
      select o->>'s' s, o->>'cur' cur, (o->>'px')::numeric px
      from public.aktie_data b cross join lateral jsonb_array_elements(b.data) o where b.name = 'stocks'
      union all
      -- kolumnerna i raden fonder: 0 id, 12 fondkurs, 13 valuta
      select 'f:' || (f->>0), f->>13, (f->>12)::numeric from jsonb_array_elements(coalesce(fo->'f', '[]'::jsonb)) f where jsonb_typeof(f->12) = 'number'
    ), rader as (
      select i.user_id, i.pf,
        i.q * w.fx * case when coalesce(k->'q'->i.s->>3, 'SEK') = a.cur then coalesce((k->'q'->i.s->>0)::numeric, a.px) else a.px end v,
        i.q * w.fx * i.p c
      from innehav i join aktier a on a.s = i.s
      cross join lateral (select case when a.cur = 'SEK' then 1 else (fx->>a.cur)::numeric end fx) w
      where i.q > 0 and i.p >= 0
    ), per as (
      select user_id, pf, round(sum(v)) v, round(sum(c)) c from rader where v is not null group by user_id, pf
    )
    select user_id, jsonb_build_array(dag, sum(v), sum(c), jsonb_object_agg(pf, jsonb_build_array(v, c))) rad from per group by user_id
  loop
    insert into public.aktie_docs as t (user_id, id, data, updated_at) values (r.user_id, 'varde', jsonb_build_object('list', jsonb_build_array(r.rad)), now())
    on conflict (user_id, id) do update set updated_at = now(), data = jsonb_build_object('list', (
      -- det senaste året sparas varje dag, äldre bara en dag i veckan, så att raden inte växer för mycket
      select jsonb_agg(e order by e->>0) from (
        select e, row_number() over (order by e->>0 desc) nr, row_number() over (partition by date_trunc('week', (e->>0)::date) order by e->>0 desc) iv from (
          select e from jsonb_array_elements(case when jsonb_typeof(t.data->'list') = 'array' then t.data->'list' else '[]'::jsonb end) e where e->>0 <> dag
          union all select r.rad) y(e)) z
      where nr <= 260 or (iv = 1 and nr <= 600)));
    n := n + 1;
  end loop;
  return n;
end $$;
revoke all on function public.aktie_spara_varde() from public, anon, authenticated, service_role;
