-- Run in the Supabase SQL editor. This keeps registration capacity checks atomic.
create unique index if not exists registrations_one_per_user_event
  on public.registrations (user_id, event_id);

create or replace function public.register_for_event(p_event_id uuid, p_user_id uuid)
returns jsonb
language plpgsql
security invoker
set search_path = ''
as $$
declare
  ev public.events%rowtype;
  reg_id uuid;
  registered integer;
begin
  select * into ev from public.events where id = p_event_id for update;
  if not found then raise exception 'Event not found'; end if;
  if lower(coalesce(ev.status, '')) <> 'open' then raise exception 'Event is closed'; end if;
  if exists (select 1 from public.registrations where user_id = p_user_id and event_id = p_event_id) then
    raise exception 'Already registered';
  end if;
  select count(*) into registered from public.registrations where event_id = p_event_id;
  if registered >= ev.capacity then raise exception 'Event is full'; end if;
  insert into public.registrations(user_id, event_id) values (p_user_id, p_event_id) returning id into reg_id;
  return jsonb_build_object('id', reg_id, 'event_id', p_event_id, 'user_id', p_user_id);
end;
$$;

grant execute on function public.register_for_event(uuid, uuid) to anon, authenticated;
