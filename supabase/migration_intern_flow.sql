-- Migration: training stage + completion certificate for the internship journey.
-- Journey: apply -> online test -> result -> offer letter (next day) -> training -> real-time project -> completion certificate.
-- Run AFTER migration_intern_test.sql and migration_intern_login.sql. Safe to re-run. (schema.sql already contains this.)

-- applications.mcq_stage now also takes: training | completed
--   null | test_open | cooldown | passed | offer_sent | training | working | submitted | completed
alter table applications add column if not exists training_started_at timestamptz;
alter table applications add column if not exists training_done_at timestamptz;
alter table applications add column if not exists completed_at timestamptz;

-- One row per training week the intern has finished (weeks unlock in order; the last one unlocks the real-time project).
create table if not exists training_progress (
  application_id bigint not null references applications(id) on delete cascade,
  week_no int not null check (week_no between 1 and 12),
  done_at timestamptz not null default now(),
  primary key (application_id, week_no)
);

-- Project completion certificate, issued when the admin approves the submitted project.
create table if not exists intern_certificates (
  id bigint generated always as identity primary key,
  cert_no text not null unique,
  application_id bigint not null unique references applications(id) on delete cascade,
  holder text not null,
  role text not null,
  months int not null,
  project_title text,
  issued_at timestamptz not null default now(),
  revoked_at timestamptz,
  revoked_reason text
);

alter table training_progress enable row level security;
alter table intern_certificates enable row level security;
