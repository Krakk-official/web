-- Restrict visitor aggregates to configured AL345 admins.
-- The public page-view RPC remains public; the admin-only stats RPC uses invoker
-- permissions and the RLS policy below to ensure only admin_users can read rows.

grant select on table public.al345_visits to authenticated;

drop policy if exists "AL345 admins can read visitor records" on public.al345_visits;
create policy "AL345 admins can read visitor records"
on public.al345_visits
for select
to authenticated
using (
  exists (
    select 1
    from public.admin_users a
    where a.user_id = (select auth.uid())
  )
);

create or replace function public.al345_visitor_stats()
returns table (today_visitors bigint, total_visitors bigint)
language sql
security invoker
set search_path = ''
as $$
  select
    count(*) filter (
      where visit_date = ((now() at time zone 'Asia/Jakarta')::date)
    )::bigint,
    count(*)::bigint
  from public.al345_visits;
$$;

revoke all on function public.al345_visitor_stats() from public;
grant execute on function public.al345_visitor_stats() to authenticated;
