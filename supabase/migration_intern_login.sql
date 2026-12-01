-- Migration (part 2): applicant login accounts + a separate Commerce question bank. Run AFTER migration_intern_test.sql. Safe to re-run.

-- 1. Applicants get a real account (role 'applicant'): email + password, dashboard at /me. They cannot see any student/admin data.
alter table users drop constraint if exists users_role_check;
alter table users add constraint users_role_check check (role in ('admin','mentor','student','member','applicant'));
alter table applications add column if not exists applicant_user_id bigint references users(id) on delete set null;
create index if not exists applications_applicant on applications (applicant_user_id);

-- 2. Questions belong to a track. Existing questions are the CS ones.
alter table mcq_questions add column if not exists track text not null default 'cs';
alter table mcq_questions drop constraint if exists mcq_questions_track_check;
alter table mcq_questions add constraint mcq_questions_track_check check (track in ('cs','commerce'));
create index if not exists mcq_questions_track_topic on mcq_questions (track, topic) where active;

-- 3. Commerce has its own test now.
update open_roles set requires_test=true where track='commerce';
