-- ExamPrep AI: accounts, roles and admin access.
-- Run this whole file in Supabase Dashboard > SQL Editor. It is safe to run again.

-- 1. One profile per Supabase Auth user -------------------------------------
create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  full_name text not null,
  role text not null default 'Student',
  created_at timestamptz not null default now()
);

alter table public.profiles add column if not exists email text;
alter table public.profiles add column if not exists requested_role text;
alter table public.profiles add column if not exists is_active boolean not null default true;
alter table public.profiles add column if not exists institution text;
alter table public.profiles add column if not exists course text;
alter table public.profiles add column if not exists study_year text;
alter table public.profiles alter column role set default 'Student';

alter table public.profiles drop constraint if exists profiles_role_check;
alter table public.profiles add constraint profiles_role_check
  check (role in ('Student', 'Faculty', 'Department / HOD', 'Admin'));

alter table public.profiles drop constraint if exists profiles_requested_role_check;
alter table public.profiles add constraint profiles_requested_role_check
  check (requested_role in ('Faculty', 'Department / HOD'));

-- 2. Create the profile automatically at sign-up -----------------------------
-- Everyone starts as a Student. The role picked on the form arrives in user
-- metadata, which the user controls, so it is stored only as a request.
create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
begin
  insert into public.profiles (id, email, full_name, requested_role)
  values (
    new.id,
    new.email,
    left(coalesce(nullif(trim(new.raw_user_meta_data ->> 'full_name'), ''),
                  nullif(trim(new.raw_user_meta_data ->> 'name'), ''),
                  split_part(new.email, '@', 1), 'User'), 120),
    case when new.raw_user_meta_data ->> 'requested_role' in ('Faculty', 'Department / HOD')
         then new.raw_user_meta_data ->> 'requested_role' end
  )
  on conflict (id) do nothing;
  return new;
end;
$$;

revoke execute on function public.handle_new_user() from public, anon, authenticated;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();

-- Add profiles for accounts that were created before this script was run.
insert into public.profiles (id, email, full_name)
select id, email,
       left(coalesce(nullif(trim(raw_user_meta_data ->> 'full_name'), ''),
                     nullif(trim(raw_user_meta_data ->> 'name'), ''),
                     split_part(email, '@', 1), 'User'), 120)
from auth.users
on conflict (id) do update set email = excluded.email;

-- 3. Admin check used by the policies ---------------------------------------
-- It lives outside the public schema so it is not exposed through the API, and
-- is "security definer" so reading profiles here does not re-trigger RLS.
create schema if not exists private;
grant usage on schema private to authenticated;

create or replace function private.is_admin()
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select exists (
    select 1 from public.profiles
    where id = (select auth.uid()) and role = 'Admin' and is_active
  );
$$;

revoke execute on function private.is_admin() from public;
grant execute on function private.is_admin() to authenticated;

-- Lets users edit their own details. There is deliberately no "update own row"
-- policy: it would also let users change their own role and status.
create or replace function public.update_my_profile(
  new_full_name text, new_institution text, new_course text, new_study_year text
)
returns void
language plpgsql
security definer
set search_path = ''
as $$
begin
  if coalesce(trim(new_full_name), '') = '' then
    raise exception 'A name is required';
  end if;
  update public.profiles
  set full_name = left(trim(new_full_name), 120),
      institution = nullif(left(trim(new_institution), 160), ''),
      course = nullif(left(trim(new_course), 160), ''),
      study_year = nullif(left(trim(new_study_year), 40), '')
  where id = (select auth.uid()) and is_active;
  if not found then
    raise exception 'No active profile for this account';
  end if;
end;
$$;

revoke execute on function public.update_my_profile(text, text, text, text) from public, anon;
grant execute on function public.update_my_profile(text, text, text, text) to authenticated;

-- 4. Row Level Security ------------------------------------------------------
alter table public.profiles enable row level security;

revoke all on table public.profiles from anon, authenticated;
grant select on table public.profiles to authenticated;
grant update (role, requested_role, is_active) on table public.profiles to authenticated;

-- Remove the policies from the first version of AUTH_SETUP.md. The insert one
-- allowed a user to give themselves any role.
drop policy if exists "Users can create their own profile" on public.profiles;
drop policy if exists "Users can read their own profile" on public.profiles;
drop policy if exists "Admins can read all profiles" on public.profiles;
drop policy if exists "Admins can update other profiles" on public.profiles;

create policy "Users can read their own profile"
on public.profiles for select to authenticated
using ((select auth.uid()) = id);

create policy "Admins can read all profiles"
on public.profiles for select to authenticated
using ((select private.is_admin()));

-- Admins cannot change their own row, so they cannot lock themselves out.
create policy "Admins can update other profiles"
on public.profiles for update to authenticated
using ((select private.is_admin()) and id <> (select auth.uid()))
with check ((select private.is_admin()) and id <> (select auth.uid()));

-- Make the API pick up the changes straight away.
notify pgrst, 'reload schema';
