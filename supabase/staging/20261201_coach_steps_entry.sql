-- Coaches can record a total on behalf of an athlete they manage.
create policy steps_insert_by_assigned_coach on public.daily_steps
for insert to authenticated with check (
  exists (select 1 from public.athletes a
    where a.id=daily_steps.athlete_id and a.coach_id=auth.uid())
);
create policy steps_update_by_assigned_coach on public.daily_steps
for update to authenticated using (
  exists (select 1 from public.athletes a
    where a.id=daily_steps.athlete_id and a.coach_id=auth.uid())
) with check (
  exists (select 1 from public.athletes a
    where a.id=daily_steps.athlete_id and a.coach_id=auth.uid())
);
