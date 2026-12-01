-- V22 finance tables. No rewrite of existing payment records.
create table public.coach_finance_entries (
  id uuid primary key default gen_random_uuid(),
  coach_id uuid not null references public.profiles(id) on delete cascade,
  scope text not null check (scope in ('personal', 'business')),
  kind text not null check (kind in ('income', 'expense')),
  category text not null check (char_length(btrim(category)) between 1 and 80),
  amount numeric(14,2) not null check (amount > 0 and amount < 1000000000000),
  occurred_on date not null default current_date,
  account text not null default 'Efectivo' check (char_length(btrim(account)) between 1 and 80),
  description text not null default '' check (char_length(description) <= 500),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index coach_finance_entries_coach_date_idx
  on public.coach_finance_entries (coach_id, occurred_on desc);

create table public.coach_finance_budgets (
  id uuid primary key default gen_random_uuid(),
  coach_id uuid not null references public.profiles(id) on delete cascade,
  month date not null check (extract(day from month) = 1),
  scope text not null check (scope in ('personal', 'business')),
  category text not null check (char_length(btrim(category)) between 1 and 80),
  limit_amount numeric(14,2) not null check (limit_amount > 0),
  created_at timestamptz not null default now(),
  unique (coach_id, month, scope, category)
);

alter table public.coach_finance_entries enable row level security;
alter table public.coach_finance_budgets enable row level security;
grant select, insert, update, delete on public.coach_finance_entries, public.coach_finance_budgets to authenticated;

create policy coach_finance_entries_owner on public.coach_finance_entries
  for all to authenticated
  using (coach_id = (select auth.uid()) and exists (
    select 1 from public.profiles where id = (select auth.uid()) and role = 'coach'
  ))
  with check (coach_id = (select auth.uid()) and exists (
    select 1 from public.profiles where id = (select auth.uid()) and role = 'coach'
  ));

create policy coach_finance_budgets_owner on public.coach_finance_budgets
  for all to authenticated
  using (coach_id = (select auth.uid()) and exists (
    select 1 from public.profiles where id = (select auth.uid()) and role = 'coach'
  ))
  with check (coach_id = (select auth.uid()) and exists (
    select 1 from public.profiles where id = (select auth.uid()) and role = 'coach'
  ));
