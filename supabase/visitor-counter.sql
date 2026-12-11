-- AL345 Visitor Counter
-- Jalankan seluruh SQL ini satu kali di Supabase Dashboard > SQL Editor.

create table if not exists public.al345_visits (
  id bigint generated always as identity primary key,
  visitor_hash text not null check (visitor_hash ~ '^[a-f0-9]{64}$'),
  visit_date date not null default ((now() at time zone 'Asia/Jakarta')::date),
  created_at timestamptz not null default now(),
  constraint al345_visits_one_per_browser_per_day unique (visitor_hash, visit_date)
);

create index if not exists al345_visits_date_idx
  on public.al345_visits (visit_date);

alter table public.al345_visits enable row level security;

drop policy if exists "AL345 visitors can record own anonymous visit" on public.al345_visits;
create policy "AL345 visitors can record own anonymous visit"
on public.al345_visits for insert
to anon, authenticated
with check (visitor_hash ~ '^[a-f0-9]{64}$');

grant usage on schema public to anon, authenticated;
grant insert on public.al345_visits to anon, authenticated;
revoke select, update, delete, truncate, references, trigger
on public.al345_visits from anon, authenticated;

create or replace function public.al345_visitor_stats()
returns table(today_visitors bigint, total_visitors bigint)
language sql
security definer
set search_path = public, pg_temp
as $$
  select
    count(*) filter (where visit_date = (now() at time zone 'Asia/Jakarta')::date),
    count(*)
  from public.al345_visits;
$$;

revoke all on function public.al345_visitor_stats() from public;
grant execute on function public.al345_visitor_stats() to anon, authenticated;

-- Segarkan cache API Supabase agar tabel dan RPC langsung dikenali.
notify pgrst, 'reload schema';
