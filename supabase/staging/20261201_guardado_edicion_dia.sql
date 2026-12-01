create function public.rename_athlete_routine_day(
  p_athlete_id uuid, p_day_id text, p_name text, p_muscles text
) returns jsonb
language plpgsql security invoker set search_path=public,pg_temp as $$
declare
  snapshot jsonb;
  day_index integer;
  saved_day jsonb;
begin
  if auth.uid() is null or not exists (
    select 1 from public.athletes where id=p_athlete_id and coach_id=auth.uid()
  ) then
    raise exception 'Ficha sin acceso.' using errcode='42501';
  end if;
  if coalesce(trim(p_name),'')='' or length(p_name)>160 or length(p_muscles)>250 then
    raise exception 'Revisá el nombre y los grupos musculares.';
  end if;
  select data into snapshot from public.athlete_snapshots
  where athlete_id=p_athlete_id for update;
  select (ordinality-1)::integer into strict day_index
    from jsonb_array_elements(snapshot->'days') with ordinality as days(day,ordinality)
    where day->>'id'=p_day_id;
  saved_day := snapshot->'days'->day_index
    || jsonb_build_object('name', trim(p_name), 'muscles', coalesce(trim(p_muscles),''));
  update public.athlete_snapshots
    set data=jsonb_set(data,array['days',day_index::text],saved_day,false), updated_at=now()
    where athlete_id=p_athlete_id
    returning data->'days'->day_index into strict saved_day;
  return saved_day;
end $$;
revoke execute on function public.rename_athlete_routine_day(uuid,text,text,text) from public, anon;
grant execute on function public.rename_athlete_routine_day(uuid,text,text,text) to authenticated;
