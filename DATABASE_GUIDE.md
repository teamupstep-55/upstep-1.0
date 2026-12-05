# UpStep Database Guide (Supabase / PostgreSQL)

Complete reference for all **44 tables** in [schema.sql](supabase/schema.sql), what each table stores, how they connect, live row counts (captured **5 Dec 2026**), and which tables are **Core Required** vs. **Feature-Optional**.

> **Important Security Note:** Every table has **Row Level Security (RLS) enabled with no public policies**, which blocks direct Supabase REST/anon key access. Only your Flask backend (connecting via `DATABASE_URL`) reads and writes data.

---

## 1. Quick Summary: Are All 44 Tables Required?

All 44 tables are actively referenced in the Flask backend (`backend/`), so **keep the full schema created** (running `schema.sql` or `flask --app app init-db` creates them all safely). However, functionally they fall into two tiers:

| Tier | Count | Meaning |
|---|---|---|
| **Core Required** | **8** | Needed for basic startup, authentication, settings, legal consents, roles, applications, and email/SMS outbox. |
| **Feature-Optional** | **36** | Only populated/used when you use that specific feature (MCQ test track, legacy per-role screening tests, interviews, 30-day cohort training, in-app chat, calendar, class directory, Razorpay payments, banner ads, automation reports). |

### Notable Empty Tables in Your Live Database Right Now
- **`mcq_questions` (0 rows)** and **`internship_repos` (0 rows)**: Currently empty in Supabase. If you want the timed 30-question MCQ test (`Software Engineer Intern` / `Commerce Intern`) to work, run `flask --app app seed-mcq` (or add questions in **Admin → Tests**) and add GitHub repo links under **Admin → Intern programme**.
- **`tests` (2 rows) / `test_questions` (10 rows)**: Currently hold demo screening tests for non-MCQ roles (e.g. `Data Analyst`), separate from the `mcq_*` tables.

---

## 2. How the Tables Connect (Architecture Diagrams)

### A. Internship Journey (Apply → Test → Interview → Training → Certificate)

```mermaid
flowchart LR
    U["users<br/>(admin, mentor, student, applicant, member)"]
    A["applications<br/>(status, pipeline, mcq_stage)"]
    OR["open_roles<br/>(track, requires_test)"]

    OR -->|"role_applied"| A
    U -.->|"applicant_user_id / user_id"| A

    subgraph MCQ["Timed MCQ Flow (CS & Commerce tracks)"]
        MQ["mcq_questions"]
        MA["mcq_attempts"]
        MAN["mcq_answers"]
        TP["training_progress"]
        IR["internship_repos"]
        RS["repo_submissions"]
        IC["intern_certificates"]
        A --> MA --> MAN
        MQ --> MAN
        A --> TP
        A --> RS
        IR -.->|"track + timeline"| RS
        A --> IC
    end

    subgraph LEGACY["Per-Role Screening Test Flow"]
        T["tests"]
        TQ["test_questions"]
        TS["test_submissions"]
        T --> TQ
        A --> TS
        T --> TS
    end

    subgraph IV["Interviews"]
        IS["interview_slots"]
        I["interviews"]
        U -->|"mentor_id"| IS
        A -.->|"application_id"| IS
        A --> I
    end
```

### B. Cohort Training, Mentors, Tasks & Certificates (Enrolled `student` Users)

```mermaid
flowchart TD
    U["users (role = student / mentor)"]
    U -->|"mentor_id (self-ref)"| U
    SG["student_groups"] --> GM["group_members"] --> U
    U -->|"mentor_id"| SG

    TT["task_templates"] --> TTI["task_template_items"]
    T["tasks"] --> TA["task_assignments"] --> U
    TTI -.->|"template_item_id"| T

    CH["channels (general / group / mentor)"] --> MSG["messages"]
    SG --> CH
    U --> CH
    U --> EV["events"]
    SG --> EV
    U --> ST["standups"]
    U --> SF["student_flags"]
    U --> AL["automation_log"]
    U --> CERT["certificates"]
```

### C. Class Directory, Legal, Payments & Ads

```mermaid
flowchart LR
    C["classes"] --> CC["class_courses"]
    C --> CR["class_reviews"]
    C --> CE["class_enquiries"]
    CS["class_submissions"] -.->|"class_id"| C
    CO["class_otps"] -.->|"ref_id"| C
    U["users (member)"] --> CR
    U -.->|"owner_user_id"| C

    AP["ad_packages"] --> AC["ad_campaigns"]
    C -.->|"class_id"| AC
    PAY["payments"] -.->|"application_id / campaign_id"| AC

    LD["legal_documents"] -.-> CON["consents"]
    U -.-> CON
    U --> AT["auth_tokens"]
```

---

## 3. Complete Table-by-Table Reference (All 44 Tables)

### Group 1: Core Auth, Configuration & Legal (5 Tables)

| Table | Live Rows | Required? | What It Contains | Key Connections |
|---|---:|---|---|---|
| **`users`** | 20 | **Core Required** | All login accounts (`admin`, `mentor`, `student`, `member`, `applicant`), hashed passwords (`scrypt`), `is_active`, `must_change_password`, `email_verified`, student `phase` (`training`/`project`), `start_date`, `training_days`, `outcome`. | Self-references `mentor_id -> users(id) ON DELETE SET NULL`. Referenced by almost all user-owned tables. |
| **`auth_tokens`** | 4 | **Core Required** | One-time SHA-256 hashed tokens for password resets (`reset`) and email verification (`verify`), with `expires_at` and `used_at`. | `user_id -> users(id) ON DELETE CASCADE`. |
| **`settings`** | 13 | **Core Required** | Key/value global app configuration (`company_name`, `tagline`, `contact_email`, `enrolment_fee_inr`, `cert_pass_mark`, `automation_enabled`, `adsense_client`, etc.). | Standalone key-value table. |
| **`legal_documents`** | 4 | **Core Required** | Versioned legal pages (`terms`, `privacy`, `refund`, `internship-terms`) editable in Admin → Legal. | Referenced logically by `consents(doc_slug, doc_version)`. |
| **`consents`** | 47 | **Core Required** | Timestamped audit log whenever someone accepts legal terms during `apply`, `register`, `class_submission`, `enrolment`, `ad_purchase`, or `review`. | `user_id -> users(id) ON DELETE SET NULL`. |

---

### Group 2: Internship Applications & Screening / MCQ Tests (8 Tables)

| Table | Live Rows | Required? | What It Contains | Key Connections |
|---|---:|---|---|---|
| **`open_roles`** | 9 | **Core Required** | Roles shown on `/apply` (`title`, `active`, `track`: `cs`/`commerce`, `requires_test` boolean). | Matched by name to `applications.role_applied`. |
| **`applications`** | 5 | **Core Required** | Internship applications: applicant contact info, college, `role_applied`, `resume_path` (Supabase Storage), `status`, `pipeline`, `mcq_stage`, `timeline_months` (1/3/4/6), `mcq_attempts_used`, `offer_due_at`, `offer_sent_at`, `access_token`. | `user_id -> users(id) ON DELETE SET NULL` (enrolled student), `applicant_user_id -> users(id) ON DELETE SET NULL` (applicant login). Unique on `(lower(email), role_applied)`. |
| **`mcq_questions`** | 0 | **Feature-Optional** *(Required for `requires_test` MCQ flow)* | Question bank for the 30-question timed MCQ test (`track`, `topic`, `question`, `option_a`..`d`, `correct`, `active`). | Referenced by `mcq_answers.question_id` and `mcq_attempts.question_ids[]`. |
| **`mcq_attempts`** | 0 | **Feature-Optional** *(Required for MCQ flow)* | Each timed MCQ test attempt (`attempt_no` 1–3, `question_ids`, server-tracked `question_shown_at`, `started_at`, `finished_at`, `score`, `passed`). | `application_id -> applications(id) ON DELETE CASCADE`. |
| **`mcq_answers`** | 0 | **Feature-Optional** *(Required for MCQ flow)* | Individual answers submitted during an `mcq_attempts` session (`answer`, `is_correct`, `answered_at`). | `attempt_id -> mcq_attempts(id) ON DELETE CASCADE`, `question_id -> mcq_questions(id) ON DELETE CASCADE`. |
| **`tests`** | 2 | **Feature-Optional** *(Non-MCQ per-role test flow)* | Per-role screening tests (`role_title`, `title`, `duration_mins`, `passing_score`). | `created_by -> users(id) ON DELETE SET NULL`. |
| **`test_questions`** | 10 | **Feature-Optional** *(Non-MCQ per-role test flow)* | Multiple-choice questions for a row in `tests`. | `test_id -> tests(id) ON DELETE CASCADE`. |
| **`test_submissions`** | 0 | **Feature-Optional** *(Non-MCQ per-role test flow)* | Submitted answers (`jsonb`), `score`, `total_marks`, `percentage`, `passed` for `tests`. | `application_id -> applications(id) ON DELETE CASCADE`, `test_id -> tests(id) ON DELETE CASCADE`. |

---

### Group 3: Interviews (2 Tables)

| Table | Live Rows | Required? | What It Contains | Key Connections |
|---|---:|---|---|---|
| **`interview_slots`** | 15 | **Feature-Optional** | Open mentor time slots (`starts_at`, `duration_mins`, `meeting_link`) that shortlisted applicants can self-book. | `mentor_id -> users(id) ON DELETE CASCADE`, `application_id -> applications(id) ON DELETE SET NULL`. |
| **`interviews`** | 0 | **Feature-Optional** | Scheduled interview record (`scheduled_date`, `scheduled_time`, `meeting_link`, `notes`, `result`: `pending`/`passed`/`failed`, `slot_id`). | `application_id -> applications(id) ON DELETE CASCADE`. |

---

### Group 4: Training, Tasks, GitHub Projects & Certificates (12 Tables)

| Table | Live Rows | Required? | What It Contains | Key Connections |
|---|---:|---|---|---|
| **`student_groups`** | 1 | **Feature-Optional** *(Cohort programme)* | Training or project batches/teams (`name`, `kind`: `training`/`project`, `description`). | `mentor_id -> users(id) ON DELETE SET NULL`. |
| **`group_members`** | 3 | **Feature-Optional** *(Cohort programme)* | Maps enrolled `student` users into `student_groups`. | `group_id -> student_groups(id) ON DELETE CASCADE`, `student_id -> users(id) ON DELETE CASCADE`. |
| **`task_templates`** | 2 | **Feature-Optional** *(Cohort programme)* | Reusable curriculum plans (e.g. default 30-day internship plan). | Parent of `task_template_items`. |
| **`task_template_items`** | 37 | **Feature-Optional** *(Cohort programme)* | Day-by-day task definitions (`day_no`, `title`, `description`, `max_points`, `due_in_days`, `grace_days`, `rubric`). | `template_id -> task_templates(id) ON DELETE CASCADE`. |
| **`tasks`** | 127 | **Feature-Optional** *(Cohort programme)* | Actual tasks instantiated for students (`title`, `due_date`, `max_points`, `kind`, `source`: `manual`/`template`/`plan`, `grace_days`, `rubric`). | `created_by -> users(id) ON DELETE SET NULL`. |
| **`task_assignments`** | 57 | **Feature-Optional** *(Cohort programme)* | Per-student task status (`pending`/`submitted`/`approved`/`rework`/`incomplete`), submission text/link, `unlock_date`, `points`, `feedback`, `ai_draft`. | `task_id -> tasks(id) ON DELETE CASCADE`, `student_id -> users(id) ON DELETE CASCADE`, `reviewed_by -> users(id) ON DELETE SET NULL`. |
| **`training_progress`** | 0 | **Feature-Optional** *(MCQ intern flow)* | Tracks completed training weeks (`week_no` 1–12) unlocked sequentially after accepting an offer letter. | `application_id -> applications(id) ON DELETE CASCADE`. |
| **`internship_repos`** | 0 | **Feature-Optional** *(MCQ intern flow)* | Starter project GitHub repos / instructions mapped to each `(track, timeline_months)` combination (`cs`/`commerce` × 1/3/4/6 months). | Standalone lookup matched by `track` and `timeline_months`. |
| **`repo_submissions`** | 0 | **Feature-Optional** *(MCQ intern flow)* | Final project links submitted by interns (`github_url`, `review_status`: `submitted`/`approved`/`changes_requested`, `review_note`). | `application_id -> applications(id) ON DELETE CASCADE`. |
| **`certificates`** | 0 | **Feature-Optional** *(Cohort programme)* | Completion certificates for enrolled `student` users (`cert_no`, `score`, `grade`, `auto`, `revoked_at`). | `user_id -> users(id) ON DELETE CASCADE`. |
| **`intern_certificates`** | 0 | **Feature-Optional** *(MCQ intern flow)* | Completion certificates issued when an admin approves `repo_submissions` (`cert_no`, `holder`, `role`, `months`, `project_title`, `revoked_at`). | `application_id -> applications(id) ON DELETE CASCADE`. |
| **`student_flags`** | 0 | **Feature-Optional** *(Automation)* | Flags raised automatically for inactive students (e.g., 4 days quiet) until resolved by staff. | `student_id -> users(id) ON DELETE CASCADE`. |

---

### Group 5: Communication, Calendar, Outbox & Automation Logs (8 Tables)

| Table | Live Rows | Required? | What It Contains | Key Connections |
|---|---:|---|---|---|
| **`outbox`** | 36 | **Core Required** | Every outgoing email, SMS, or WhatsApp message (`to_email`, `subject`, `body`, `channel`, `status`: `logged`/`queued`/`sent`/`failed`, `sent_at`). Also tracks daily email budget (`EMAIL_DAILY_LIMIT`). | Standalone log/queue table. |
| **`channels`** | 3 | **Feature-Optional** *(In-app chat)* | Chat rooms: one `general` room, one per `group`, and one direct `mentor` room per student. | `group_id -> student_groups(id) ON DELETE CASCADE`, `student_id -> users(id) ON DELETE CASCADE`. |
| **`messages`** | 0 | **Feature-Optional** *(In-app chat)* | Chat messages inside `channels`. | `channel_id -> channels(id) ON DELETE CASCADE`, `sender_id -> users(id) ON DELETE SET NULL`. |
| **`events`** | 5 | **Feature-Optional** *(Calendar)* | Classes, standups, mock interviews, workshops with recurrence (`none`/`weekdays`/`weekly`). | `group_id -> student_groups(id) ON DELETE CASCADE`, `student_id -> users(id) ON DELETE CASCADE`, `created_by -> users(id) ON DELETE SET NULL`. |
| **`standups`** | 0 | **Feature-Optional** *(Cohort programme)* | Daily student stand-up check-ins (`day`, `yesterday`, `today`, `blockers`). | `student_id -> users(id) ON DELETE CASCADE`. |
| **`announcements`** | 1 | **Feature-Optional** *(Cohort programme)* | Staff announcements shown on dashboards. | `created_by -> users(id) ON DELETE SET NULL`. |
| **`automation_log`** | 3 | **Feature-Optional** *(Automation)* | Log of every automated action (`kind`, `ref_type`, `ref_id`, `detail`, `dedupe_key` to prevent duplicates, `reversible`, `undone_at`). | `student_id -> users(id) ON DELETE CASCADE`. |
| **`reports`** | 0 | **Feature-Optional** *(Automation)* | Stored weekly admin summary reports and mentor stand-up digests. | Standalone log table. |

---

### Group 6: Pune Class Directory (6 Tables)

| Table | Live Rows | Required? | What It Contains | Key Connections |
|---|---:|---|---|---|
| **`classes`** | 12 | **Feature-Optional** *(Class Directory)* | Coaching institute listings (`slug`, `name`, `category`, `area`, contact info, `mode`, `verified`, `status`: `pending`/`live`/`hidden`, `rating_sum`, `rating_count`, `manage_token_hash`). | `owner_user_id -> users(id) ON DELETE SET NULL`. |
| **`class_courses`** | 20 | **Feature-Optional** *(Class Directory)* | Courses and min/max fee ranges offered by each class. | `class_id -> classes(id) ON DELETE CASCADE`. |
| **`class_reviews`** | 30 | **Feature-Optional** *(Class Directory)* | Student/member ratings (1–5) and review text (`status`: `pending`/`live`/`held`/`removed`, spam `flag_reason`, hashed IP). | `class_id -> classes(id) ON DELETE CASCADE`, `user_id -> users(id) ON DELETE CASCADE`. |
| **`class_enquiries`** | 0 | **Feature-Optional** *(Class Directory)* | Callback enquiries submitted on a class page (`name`, `phone`, `message`, `status`: `new`/`contacted`/`closed`). | `class_id -> classes(id) ON DELETE CASCADE`. |
| **`class_submissions`** | 0 | **Feature-Optional** *(Class Directory)* | Public `/list-your-class` pending submissions waiting for admin approval. | `class_id -> classes(id) ON DELETE SET NULL`. |
| **`class_otps`** | 0 | **Feature-Optional** *(Class Directory)* | Hashed SMS OTPs for verifying phone ownership when claiming or submitting a listing. | References `classes.id` or `class_submissions.id` logically via `(scope, ref_id)`. |

---

### Group 7: Payments & Sponsored Ads (3 Tables + 1 Sequence)

| Table | Live Rows | Required? | What It Contains | Key Connections |
|---|---:|---|---|---|
| **`payments`** | 0 | **Feature-Optional** *(Paid enrolment / Ads)* | Payment orders, invoices (`invoice_seq`), Razorpay/demo provider IDs, `amount_paise`, `status` (`created`/`paid`/`failed`/`refunded`/`disputed`), `meta` (`jsonb`). | `application_id -> applications(id) ON DELETE SET NULL`, `campaign_id` (links to `ad_campaigns.id`). |
| **`ad_packages`** | 3 | **Feature-Optional** *(Sponsored Ads)* | Predefined banner ad packages (`dir-7`, `dir-30`, `page-30`) with duration and price in paise. | Parent of `ad_campaigns`. |
| **`ad_campaigns`** | 1 | **Feature-Optional** *(Sponsored Ads)* | Advertiser campaigns (`headline`, `link_url`, `status`, `impressions`, `clicks`, `starts_on`, `ends_on`). | `class_id -> classes(id) ON DELETE SET NULL`, `package_id -> ad_packages(id)`. |

---

## 4. Practical Notes for Cleanup & Production

1. **Removing Demo Data Safely:**
   Your live database currently contains demo seed rows (for example `admin@demo.test`, `mentor@demo.test`, `student1@demo.test`..`student7@demo.test`, `member1@demo.test`..`member5@demo.test`, 12 sample `classes`, 1 sample `ad_campaigns`, 2 sample `tests`, 15 `interview_slots`, and 2 `task_templates`).
   - Deleting a demo user from `users` automatically cascades or sets `NULL` on dependent tables — **except** rows in `applications` stay unless you also delete them from `applications`.
   - Keep `settings`, `legal_documents`, `open_roles`, `ad_packages`, and the `general` row in `channels` (required starter config).
2. **Don't Drop Unused Tables Manually:**
   Even if you don't use payments, ads, or the class directory right now, leaving those empty tables in place prevents runtime SQL errors on routes/jobs that check them (like `cron/run` or `/api/public/info`).
