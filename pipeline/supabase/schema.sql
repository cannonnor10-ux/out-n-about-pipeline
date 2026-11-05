-- Out N About review store (Supabase free tier). Run once in the Supabase SQL editor.
-- Reviewers sign in with email magic links; only emails in public.reviewers can read or write decisions.
create table if not exists public.reviewers (
  email text primary key,
  name text,
  added_at timestamptz default now()
);
create table if not exists public.review_decisions (
  id bigint generated always as identity primary key,
  kind text not null check (kind in ('event', 'hike', 'camping', 'sponsor')),
  item_id text not null,
  status text not null check (status in ('pending', 'approved', 'rejected')),
  note text,
  reviewer_email text not null default (auth.jwt() ->> 'email'),
  decided_at timestamptz not null default now()
);
create index if not exists review_decisions_item on public.review_decisions (kind, item_id, decided_at desc);
-- latest decision per item
create or replace view public.review_latest as
  select distinct on (kind, item_id) kind, item_id, status, note, reviewer_email, decided_at
  from public.review_decisions order by kind, item_id, decided_at desc;
alter view public.review_latest set (security_invoker = true);
revoke all on public.review_latest from anon;

alter table public.reviewers enable row level security;
alter table public.review_decisions enable row level security;
create or replace function public.is_reviewer() returns boolean language sql stable security definer as $$
  select exists (select 1 from public.reviewers r where lower(r.email) = lower(auth.jwt() ->> 'email'))
$$;
create policy reviewers_read on public.reviewers for select using (public.is_reviewer());
create policy decisions_read on public.review_decisions for select using (public.is_reviewer());
create policy decisions_insert on public.review_decisions for insert
  with check (public.is_reviewer() and reviewer_email = (auth.jwt() ->> 'email'));
-- no update or delete policies: the log is append-only
-- Allowlist (fill in the real addresses):
-- insert into public.reviewers (email, name) values ('cannon@example.com', 'Cannon'), ('carrol@example.com', 'Carrol');

-- ---------------------------------------------------------------- cookie-free click counts
-- The site calls POST /rest/v1/rpc/count_click with the public anon key. Only daily totals are kept:
-- no IP, no user agent, no cookie, no visitor id. Anon can call the function but cannot read or write the table.
create table if not exists public.click_counts (
  day    date not null default (now() at time zone 'America/Denver')::date,
  medium text not null check (medium in ('bio','story','reel','direct')),
  link   text not null check (length(link) <= 80),
  n      bigint not null default 0,
  primary key (day, medium, link)
);
alter table public.click_counts enable row level security;
create policy "reviewers read counts" on public.click_counts for select using (public.is_reviewer());

create or replace function public.count_click(p_medium text, p_link text)
returns void language sql security definer set search_path = public as $$
  insert into click_counts(medium, link, n)
  select case when p_medium in ('bio','story','reel') then p_medium else 'direct' end,
         left(regexp_replace(coalesce(p_link,''), '[^a-z0-9:_-]', '', 'g'), 80), 1
  where p_link ~ '^(view|bio|sponsor):'
  on conflict (day, medium, link) do update set n = click_counts.n + 1;
$$;
revoke all on function public.count_click(text, text) from public;
grant execute on function public.count_click(text, text) to anon, authenticated;
