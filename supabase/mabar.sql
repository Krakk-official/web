-- AL345: shared Cari Mabar board
-- Run this entire file once in Supabase Dashboard > SQL Editor.

create table if not exists public.mabar_posts (
  squad_id text primary key,
  game text not null check (game in ('Mobile Legends','Free Fire','PUBG Mobile','Roblox','Genshin Impact','Honkai: Star Rail')),
  nickname text not null check (char_length(nickname) between 1 and 28),
  player_id text not null default '' check (char_length(player_id) <= 40),
  rank text not null default '' check (char_length(rank) <= 32),
  role text not null default '' check (char_length(role) <= 32),
  mode text not null default '' check (char_length(mode) <= 40),
  play_at timestamptz not null,
  note text not null default '' check (char_length(note) <= 180),
  created_at timestamptz not null default now(),
  expires_at timestamptz not null
);

create index if not exists mabar_posts_expires_created_idx
  on public.mabar_posts (expires_at desc, created_at desc);

create or replace function public.al345_set_mabar_expiry()
returns trigger
language plpgsql
set search_path = public
as $$
begin
  new.created_at := now();
  new.expires_at := now() + interval '24 hours';
  return new;
end;
$$;

drop trigger if exists al345_mabar_expiry on public.mabar_posts;
create trigger al345_mabar_expiry
before insert on public.mabar_posts
for each row execute function public.al345_set_mabar_expiry();

alter table public.mabar_posts enable row level security;

drop policy if exists "Public can read active mabar posts" on public.mabar_posts;
create policy "Public can read active mabar posts"
on public.mabar_posts for select
to anon, authenticated
using (expires_at > now());

drop policy if exists "Public can create mabar posts" on public.mabar_posts;
create policy "Public can create mabar posts"
on public.mabar_posts for insert
to anon, authenticated
with check (
  squad_id ~ '^A3-[A-Z0-9]{10}$'
  and game in ('Mobile Legends','Free Fire','PUBG Mobile','Roblox','Genshin Impact','Honkai: Star Rail')
  and char_length(nickname) between 1 and 28
  and char_length(player_id) <= 40
  and char_length(rank) <= 32
  and char_length(role) <= 32
  and char_length(mode) <= 40
  and char_length(note) <= 180
  and expires_at > now()
);

grant usage on schema public to anon, authenticated;
grant select, insert on public.mabar_posts to anon, authenticated;
revoke update, delete, truncate, references, trigger on public.mabar_posts from anon, authenticated;

-- No public update/delete access. Expired records are hidden automatically.
