-- Migration: daily internship progress calendar, Day-1 repo link, and final README confirmation.
-- Safe to re-run (schema.sql also contains these definitions).

alter table applications add column if not exists project_repo_url text;
alter table applications add column if not exists project_repo_saved_at timestamptz;
alter table repo_submissions add column if not exists readme_confirmed boolean not null default false;

create table if not exists intern_daily_logs (
  application_id bigint not null references applications(id) on delete cascade,
  day_no int not null check (day_no between 1 and 366),
  completed boolean not null default false,
  mentor_note text,
  updated_at timestamptz not null default now(),
  primary key (application_id, day_no)
);

alter table intern_daily_logs enable row level security;

create table if not exists intern_weekly_updates (
  application_id bigint not null references applications(id) on delete cascade,
  week_no int not null check (week_no between 1 and 52),
  github_url text not null,
  note text,
  updated_at timestamptz not null default now(),
  primary key (application_id, week_no)
);

alter table intern_weekly_updates enable row level security;

alter table applications add column if not exists mentor_id bigint references users(id);
