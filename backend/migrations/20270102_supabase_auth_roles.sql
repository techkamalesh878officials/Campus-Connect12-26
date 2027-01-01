-- Supabase Auth profile bridge and baseline access controls.
-- Public sign-up can create students and organizers only. Promote admins manually.
create schema if not exists app_private;
revoke all on schema app_private from public, anon, authenticated;

create or replace function app_private.sync_auth_user_to_profile()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
declare
  requested_role text;
begin
  requested_role := coalesce(new.raw_user_meta_data ->> 'role', 'student');
  if requested_role = 'student' then
    requested_role := 'attendee';
  elsif requested_role not in ('organizer') then
    requested_role := 'attendee';
  end if;
  insert into public.users (id, email, role)
  values (new.id, new.email, requested_role)
  on conflict (id) do update set email = excluded.email;
  return new;
end;
$$;

-- Existing installs may constrain roles to attendee/organizer. Expand that
-- constraint so the Admin role can be assigned without replacing the table.
do $$
declare
  role_check record;
begin
  for role_check in
    select conname
    from pg_catalog.pg_constraint
    where conrelid = 'public.users'::regclass
      and contype = 'c'
      and pg_catalog.pg_get_constraintdef(oid) ilike '%role%'
  loop
    execute pg_catalog.format('alter table public.users drop constraint %I', role_check.conname);
  end loop;
end;
$$;

alter table public.users
  add constraint campusconnect_users_role_check
  check (role in ('attendee', 'student', 'organizer', 'admin'));

drop trigger if exists campusconnect_auth_profile on auth.users;
create trigger campusconnect_auth_profile
after insert on auth.users
for each row execute function app_private.sync_auth_user_to_profile();

alter table public.users enable row level security;
alter table public.events enable row level security;
alter table public.registrations enable row level security;

revoke all on public.users, public.events, public.registrations from anon;
revoke insert, update, delete on public.users, public.events, public.registrations from authenticated;
grant select on public.users, public.events, public.registrations to authenticated;

-- Keep capacity edits and event removal serialized with register_for_event(),
-- which locks the same event row before checking capacity.
create or replace function public.update_event_atomic(
  p_event_id uuid,
  p_title text default null,
  p_capacity integer default null,
  p_status text default null
)
returns jsonb
language plpgsql
security invoker
set search_path = ''
as $$
declare
  ev public.events%rowtype;
  registered integer;
begin
  select * into ev from public.events where id = p_event_id for update;
  if not found then raise exception 'Event not found'; end if;
  if p_title is not null and pg_catalog.btrim(p_title) = '' then raise exception 'Event title cannot be empty'; end if;
  if p_capacity is not null then
    if p_capacity < 1 then raise exception 'Capacity must be positive'; end if;
    select count(*) into registered from public.registrations where event_id = p_event_id;
    if p_capacity < registered then raise exception 'Capacity cannot be lower than current registrations'; end if;
  end if;
  if p_status is not null and p_status not in ('open', 'closed') then raise exception 'Event status must be open or closed'; end if;
  update public.events set
    title = coalesce(p_title, title),
    capacity = coalesce(p_capacity, capacity),
    status = coalesce(p_status, status)
  where id = p_event_id
  returning * into ev;
  return pg_catalog.to_jsonb(ev);
end;
$$;

create or replace function public.delete_event_atomic(p_event_id uuid)
returns boolean
language plpgsql
security invoker
set search_path = ''
as $$
declare
  ev_id uuid;
begin
  select id into ev_id from public.events where id = p_event_id for update;
  if not found then raise exception 'Event not found'; end if;
  delete from public.registrations where event_id = p_event_id;
  delete from public.events where id = p_event_id;
  return true;
end;
$$;

create or replace function public.event_registration_counts(p_event_ids uuid[])
returns table(event_id uuid, registration_count bigint)
language sql
security invoker
set search_path = ''
as $$
  select requested.event_id, pg_catalog.count(r.id) as registration_count
  from pg_catalog.unnest(p_event_ids) as requested(event_id)
  left join public.registrations r on r.event_id = requested.event_id
  group by requested.event_id
$$;

revoke all on function public.update_event_atomic(uuid, text, integer, text) from public, anon, authenticated;
revoke all on function public.delete_event_atomic(uuid) from public, anon, authenticated;
revoke all on function public.event_registration_counts(uuid[]) from public, anon, authenticated;
grant execute on function public.update_event_atomic(uuid, text, integer, text) to service_role;
grant execute on function public.delete_event_atomic(uuid) to service_role;
grant execute on function public.event_registration_counts(uuid[]) to service_role;

do $$
begin
  if to_regprocedure('public.register_for_event(uuid,uuid)') is not null then
    execute 'revoke execute on function public.register_for_event(uuid, uuid) from public, anon, authenticated';
    execute 'grant execute on function public.register_for_event(uuid, uuid) to service_role';
  end if;
end;
$$;

drop policy if exists "campusconnect users read own profile" on public.users;
create policy "campusconnect users read own profile"
on public.users for select to authenticated
using (id = (select auth.uid()));

drop policy if exists "campusconnect authenticated event browse" on public.events;
create policy "campusconnect authenticated event browse"
on public.events for select to authenticated
using (true);

drop policy if exists "campusconnect students read own registrations" on public.registrations;
create policy "campusconnect students read own registrations"
on public.registrations for select to authenticated
using (user_id = (select auth.uid()));

-- Create an Auth account first, then run once for the intended admin email:
-- update public.users u set role = 'admin'
-- where u.id = (select id from auth.users where lower(email) = lower('admin@your-school.edu'));
