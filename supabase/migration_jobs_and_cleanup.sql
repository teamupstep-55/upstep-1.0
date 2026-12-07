-- Remote jobs board (Remotive, Arbeitnow, Jobicy India, Himalayas, RemoteOK, Greenhouse Pune/Remote)
-- and removal of daily standups table.

drop table if exists standups cascade;

create table if not exists remote_jobs (
  id bigserial primary key,
  title text not null,
  company text not null,
  source text not null default 'remote',      -- greenhouse | jobicy | himalayas | remotive | remoteok | arbeitnow | linkedin | google | curated
  category text not null default 'software',  -- software | frontend | python | data | uiux | marketing | hr
  job_type text not null default 'Remote',
  location text not null default 'Remote',
  apply_url text not null,
  description text,
  featured boolean not null default false,
  is_active boolean not null default true,
  external_id text,
  fetched_at timestamptz not null default now(),
  created_at timestamptz not null default now()
);

create unique index if not exists ux_remote_jobs_source_ext
  on remote_jobs(source, external_id) where external_id is not null;
create index if not exists ix_remote_jobs_active
  on remote_jobs(is_active, featured desc, fetched_at desc);

alter table remote_jobs enable row level security;
