-- AL345 production hardening: least-privilege table grants and RPC execution.
-- RLS policies remain the row-level boundary; these grants remove unnecessary SQL privileges.

revoke all privileges on table public.admin_users from anon, authenticated;
grant select on table public.admin_users to authenticated;

revoke insert, update, delete, truncate, references, trigger on table public.movies from anon;
revoke truncate, references, trigger on table public.movies from authenticated;
grant select on table public.movies to anon, authenticated;

revoke update, delete, truncate, references, trigger on table public.mabar_posts from anon, authenticated;
grant select, insert on table public.mabar_posts to anon, authenticated;

revoke all privileges on table public.al345_visits from anon, authenticated;
grant select on table public.al345_visits to authenticated;

revoke all on function public.al345_record_visit(text) from public;
revoke all on function public.al345_record_visit(text) from authenticated;
grant execute on function public.al345_record_visit(text) to anon;

revoke all on function public.al345_visitor_stats() from public, anon;
grant execute on function public.al345_visitor_stats() to authenticated;

revoke all on function public.is_alb345_admin() from public, anon;
grant execute on function public.is_alb345_admin() to authenticated;

revoke all on function public.al345_set_mabar_expiry() from public, anon, authenticated;
