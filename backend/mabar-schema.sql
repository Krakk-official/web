-- AL345 Squad Finder — Supabase (PostgreSQL)
-- Jalankan sekali di Supabase Dashboard > SQL Editor.

create table if not exists public.mabar_posts (
  id uuid primary key default gen_random_uuid(),
  squad_id text not null unique default (
    'A3-' || upper(substr(replace(gen_random_uuid()::text, '-', ''), 1, 8))
  ),
  game text not null check (game in (
    'Mobile Legends', 'Free Fire', 'PUBG Mobile',
    'Roblox', 'Genshin Impact', 'Honkai: Star Rail'
  )),
  nickname text not null check (char_length(btrim(nickname)) between 1 and 28),
  player_id text not null default '' check (char_length(player_id) <= 40),
  rank text not null default '' check (char_length(rank) <= 32),
  role text not null default '' check (char_length(role) <= 32),
  mode text not null default '' check (char_length(mode) <= 40),
  play_at timestamptz not null,
  note text not null default '' check (char_length(note) <= 180),
  created_at timestamptz not null default now(),
  expires_at timestamptz not null default (now() + interval '24 hours'),
  constraint mabar_schedule_valid check (
    play_at >= now() - interval '1 minute'
    and play_at <= now() + interval '30 days'
  ),
  constraint mabar_expiry_valid check (
    created_at >= now() - interval '1 minute'
    and created_at <= now() + interval '1 minute'
    and expires_at >= now() + interval '23 hours'
    and expires_at <= now() + interval '25 hours'
  )
);

create index if not exists mabar_posts_active_idx
  on public.mabar_posts (expires_at, created_at desc);

alter table public.mabar_posts enable row level security;

drop policy if exists "Public can read active mabar posts" on public.mabar_posts;
create policy "Public can read active mabar posts"
  on public.mabar_posts for select to anon, authenticated
  using (expires_at > now());

drop policy if exists "Public can create validated mabar posts" on public.mabar_posts;
create policy "Public can create validated mabar posts"
  on public.mabar_posts for insert to anon, authenticated
  with check (
    char_length(btrim(nickname)) between 1 and 28
    and game in (
      'Mobile Legends', 'Free Fire', 'PUBG Mobile',
      'Roblox', 'Genshin Impact', 'Honkai: Star Rail'
    )
    and play_at >= now() - interval '1 minute'
    and play_at <= now() + interval '30 days'
    and created_at >= now() - interval '1 minute'
    and created_at <= now() + interval '1 minute'
    and expires_at >= now() + interval '23 hours'
    and expires_at <= now() + interval '25 hours'
  );

-- Aktifkan realtime untuk papan mabar (aman dijalankan ulang).
do $$
begin
  if not exists (
    select 1 from pg_publication_tables
    where pubname = 'supabase_realtime'
      and schemaname = 'public'
      and tablename = 'mabar_posts'
  ) then
    alter publication supabase_realtime add table public.mabar_posts;
  end if;
end $$;

-- Hak akses API publik; RLS di atas tetap membatasi baris yang boleh dibaca/ditulis.
grant select, insert on public.mabar_posts to anon, authenticated;
