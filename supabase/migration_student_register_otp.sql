-- Student registration with email OTP verification + stored track & resume
alter table users add column if not exists track text;
alter table users add column if not exists resume_path text;
alter table users add column if not exists resume_name text;

create table if not exists email_otps (
  email text primary key,
  code_hash text not null,
  expires_at timestamptz not null,
  created_at timestamptz not null default now()
);

alter table email_otps enable row level security;
