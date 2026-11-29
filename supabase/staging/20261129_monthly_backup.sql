create table public.monthly_backup_destinations (
  athlete_id uuid primary key references public.athletes(id) on delete cascade,
  folder_id text not null,
  file_id text not null unique
);
create table public.monthly_backups (
  athlete_id uuid not null references public.athletes(id) on delete cascade,
  month date not null check (extract(day from month)=1),
  measurement jsonb not null,
  photos jsonb not null,
  revision bigint not null default 1,
  exported_revision bigint not null default 0,
  primary key (athlete_id,month)
);
alter table public.monthly_backup_destinations enable row level security;
alter table public.monthly_backups enable row level security;
revoke all on public.monthly_backup_destinations, public.monthly_backups from anon, authenticated;

create function public.finalize_monthly_backup(p_athlete uuid, p_date date)
returns text language plpgsql security definer set search_path=public,pg_temp as $$
declare
  measurement jsonb;
  photos jsonb;
  month_start date := date_trunc('month',p_date::timestamp)::date;
begin
  if not exists(select 1 from public.athletes where id=p_athlete and user_id=auth.uid()) then
    raise exception 'Ficha sin acceso.' using errcode='42501';
  end if;
  -- Serialize submissions for this athlete before taking a fresh snapshot.
  perform 1 from public.athletes where id=p_athlete for update;
  select to_jsonb(m) into measurement from public.body_measurements m
    where athlete_id=p_athlete and measured_on=p_date;
  if measurement is null then raise exception 'Primero guardá las medidas de la fecha elegida.'; end if;
  -- Match the exact day. Photos from a different check-in are never attached.
  select coalesce(jsonb_agg(jsonb_build_object('pose',p.pose,'storage_path',p.storage_path)
    order by p.pose,p.storage_path),'[]'::jsonb) into photos
  from public.progress_photos p where athlete_id=p_athlete and taken_on=p_date
    and split_part(storage_path,'/',1)=p_athlete::text;
  insert into public.monthly_backups as b(athlete_id,month,measurement,photos)
    values(p_athlete,month_start,measurement,photos)
    on conflict(athlete_id,month) do update set measurement=excluded.measurement,
      photos=excluded.photos,revision=b.revision+1
    where (b.measurement,b.photos) is distinct from (excluded.measurement,excluded.photos);
  return 'saved';
end $$;
revoke all on function public.finalize_monthly_backup(uuid,date) from public,anon;
grant execute on function public.finalize_monthly_backup(uuid,date) to authenticated;
