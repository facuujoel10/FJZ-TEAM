create or replace function public.commit_workout_session_v202(
  p_athlete_id uuid,p_day_id text,p_day jsonb,p_session jsonb
)
returns timestamptz
language plpgsql
set search_path to 'public','pg_temp'
as $$
declare
  v_updated timestamptz;
  v_uid uuid:=auth.uid();
  v_days jsonb;
  v_sessions jsonb;
  v_drafts jsonb;
begin
  if v_uid is null then raise exception 'not authenticated'; end if;
  if p_session is null or nullif(p_session->>'id','') is null then raise exception 'invalid session'; end if;
  if not exists(
    select 1 from public.athletes a
    where a.id=p_athlete_id and (a.coach_id=v_uid or a.user_id=v_uid)
  ) then raise exception 'not allowed'; end if;

  -- Serialize the read/modify/write cycle for this athlete. A second device
  -- must merge its session with the snapshot committed by the first.
  perform 1 from public.athlete_snapshots
  where athlete_id = p_athlete_id for update;
  if not found then raise exception 'snapshot not found'; end if;

  select coalesce(jsonb_agg(
    case when d.day->>'id'=p_day_id then p_day else d.day end order by d.ord
  ),'[]'::jsonb)
  into v_days
  from public.athlete_snapshots s
  cross join lateral jsonb_array_elements(
    case when jsonb_typeof(coalesce(s.data->'days','[]'::jsonb))='array'
      then coalesce(s.data->'days','[]'::jsonb) else '[]'::jsonb end
  ) with ordinality d(day,ord)
  where s.athlete_id=p_athlete_id;

  select coalesce(jsonb_agg(x.sess order by x.ord)
    filter(where nullif(x.sess->>'id','')<>nullif(p_session->>'id','')),'[]'::jsonb)
    || jsonb_build_array(p_session)
  into v_sessions
  from public.athlete_snapshots s
  left join lateral jsonb_array_elements(
    case when jsonb_typeof(coalesce(s.data->'sessions','[]'::jsonb))='array'
      then coalesce(s.data->'sessions','[]'::jsonb) else '[]'::jsonb end
  ) with ordinality x(sess,ord) on true
  where s.athlete_id=p_athlete_id;

  select coalesce(s.data->'workoutDrafts','{}'::jsonb)-p_day_id
  into v_drafts
  from public.athlete_snapshots s where s.athlete_id=p_athlete_id;

  update public.athlete_snapshots s
  set data=jsonb_set(
      jsonb_set(
        jsonb_set(
          jsonb_set(s.data,'{days}',coalesce(v_days,'[]'::jsonb),true),
          '{sessions}',coalesce(v_sessions,jsonb_build_array(p_session)),true
        ),
        '{workoutDrafts}',coalesce(v_drafts,'{}'::jsonb),true
      ),
      '{lastWorkout}',to_jsonb(coalesce(p_session->>'date','')),true
    ),
    updated_at=now()
  where s.athlete_id=p_athlete_id
  returning s.updated_at into v_updated;

  if v_updated is null then raise exception 'snapshot not found'; end if;
  return v_updated;
end;
$$;
