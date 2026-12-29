-- Run once on the account project, before switching traffic to the new build.
begin;
create table if not exists public.ona_saves (
  owner_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  item_key text not null check (char_length(item_key) between 3 and 250),
  item jsonb not null check (jsonb_typeof(item)='object' and octet_length(item::text) <= 20000
    and item ? 'k' and item->>'k'=item_key),
  primary key(owner_id,item_key)
);
alter table public.ona_saves enable row level security;
revoke all on public.ona_saves from anon, authenticated, public;
grant select,insert,update,delete on public.ona_saves to authenticated;
drop policy if exists own_items on public.ona_saves;
create policy own_items on public.ona_saves for all to authenticated
 using (owner_id = (select auth.uid()) and not coalesce((auth.jwt()->>'is_anonymous')::boolean,false))
 with check (owner_id = (select auth.uid()) and not coalesce((auth.jwt()->>'is_anonymous')::boolean,false));

-- Editor access is independent of review decisions and cannot be self-granted.
create schema if not exists ona_private;
revoke all on schema ona_private from anon, authenticated, public;
create table if not exists ona_private.photo_editors(email text primary key);
revoke all on ona_private.photo_editors from anon, authenticated, public;
create or replace function public.ona_photo_editor() returns boolean
language sql stable security definer set search_path='' as $$
 select exists(select from auth.users u join ona_private.photo_editors e on e.email=lower(u.email)
   where u.id=auth.uid() and u.email_confirmed_at is not null and not u.is_anonymous)
$$;
revoke all on function public.ona_photo_editor() from public, anon;
grant execute on function public.ona_photo_editor() to authenticated;

-- Public images, private write permission. No original images or EXIF retained by the uploader.
insert into storage.buckets(id,name,public,file_size_limit,allowed_mime_types)
 values ('ona-event-photos','ona-event-photos',true,2097152,array['image/jpeg'])
 on conflict (id) do nothing;
drop policy if exists ona_editor_upload on storage.objects;
create policy ona_editor_upload on storage.objects for insert to authenticated with check (
  bucket_id='ona-event-photos' and name ~ '^[a-f0-9-]{36}[.]jpg$' and (select public.ona_photo_editor()));
drop policy if exists ona_editor_view on storage.objects;
create policy ona_editor_view on storage.objects for select to authenticated
 using(bucket_id='ona-event-photos' and (select public.ona_photo_editor()));
drop policy if exists ona_editor_remove on storage.objects;
create policy ona_editor_remove on storage.objects for delete to authenticated
 using(bucket_id='ona-event-photos' and (select public.ona_photo_editor()));
create table if not exists public.ona_event_photos(
 event_id text primary key check (char_length(event_id) between 1 and 200),
 filename text unique not null check (filename ~ '^[a-f0-9-]{36}[.]jpg$')
);
alter table public.ona_event_photos enable row level security;
revoke all on public.ona_event_photos from anon,authenticated,public;
grant select on public.ona_event_photos to anon,authenticated;
grant insert,update,delete on public.ona_event_photos to authenticated;
drop policy if exists public_images on public.ona_event_photos;
create policy public_images on public.ona_event_photos for select to anon, authenticated using(true);
drop policy if exists photo_editors on public.ona_event_photos;
create policy photo_editors on public.ona_event_photos for all to authenticated
 using ((select public.ona_photo_editor())) with check ((select public.ona_photo_editor()));
notify pgrst, 'reload schema';
commit;
