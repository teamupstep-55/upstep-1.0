"""Role-wise weekly training & progressive project curriculum with task-specific interview questions.

Rules by internship timeline:
  - 1 month  (4 weeks):  Week 1 training (2 mini-projects), Weeks 2-3 projects, Week 4 full capstone
  - 3 months (12 weeks): Week 1 training (2 mini-projects), Weeks 2-11 progressive projects, Week 12 full capstone
  - 4 months (16 weeks): Weeks 1-2 training (2 mini-projects/week), Weeks 3-15 progressive projects, Week 16 full capstone
  - 6 months (24 weeks): Weeks 1-2 training (2 mini-projects/week), Weeks 3-23 progressive projects, Week 24 full capstone
"""

from datetime import timedelta

# ------------------------------------------------------------------ curriculum bank
_FULLSTACK = {
    "role": "Full Stack Developer",
    "training_pairs": [
        {
            "title": "Week 1 · Training (2 Small Projects): Git + Responsive UI & JS Basics",
            "mini_projects": [
                "Mini-Project 1: Personal Developer Profile & Semantic HTML/CSS Landing Card (Flexbox/Grid + mobile responsive layout, pushed to a clean GitHub repo with feature branches).",
                "Mini-Project 2: Interactive JS Task Counter & LocalStorage Notes Widget (DOM events, form validation, filter pills, and persistent state).",
            ],
            "interview_questions": [
                "What is the difference between git merge and git rebase, and when would you use each in a team repo?",
                "How do CSS Flexbox and CSS Grid differ, and how do you make a multi-column page responsive without horizontal scroll?",
                "Explain event delegation in JavaScript and why it improves performance on dynamic lists.",
            ],
        },
        {
            "title": "Week 2 · Training (2 Small Projects): React State & REST JSON API",
            "mini_projects": [
                "Mini-Project 3: React Reusable Component Starter (Searchable User Directory using useState/useEffect and clean props separation).",
                "Mini-Project 4: Python/Node Mini REST Endpoint (/health + CRUD in-memory JSON service with HTTP status codes and Postman/curl verification).",
            ],
            "interview_questions": [
                "What happens if you omit a dependency in React's useEffect dependency array?",
                "Compare HTTP status codes 200, 201, 400, 401, 403, 404, and 409 in REST APIs.",
                "Why should frontend validation never replace backend server validation?",
            ],
        },
    ],
    "projects": [
        ("Basic", "Multi-Page React Router Portfolio & API Consumer", "Build a React SPA with nested routes, async loading/error states, and reusable API client helpers.", [
            "How does client-side routing differ from server-side routing, and what fallback does the server need on refresh?",
            "How do you handle race conditions or unmounted component updates inside useEffect fetch calls?",
            "Why wrap fetch logic in a centralized API helper instead of calling fetch directly in every component?",
        ]),
        ("Basic", "PostgreSQL Schema Design & CRUD Service", "Design normalized relational tables with foreign keys, constraints, and parameterized CRUD endpoints.", [
            "What is SQL injection and why do parameterized queries prevent it completely?",
            "When should you use ON DELETE CASCADE vs ON DELETE SET NULL on a foreign key?",
            "Explain the difference between a primary key, a unique index, and a composite key.",
        ]),
        ("Basic", "JWT Authentication, Hashing & Role Guards", "Implement signup, salted password hashing, expiring JWT login, and protected route middleware.", [
            "Why use salted adaptive password hashes (bcrypt/scrypt/PBKDF2) instead of SHA-256?",
            "How do you handle token expiration and unauthorized (401) vs forbidden (403) responses?",
            "What security risks come with storing JWTs in localStorage vs HttpOnly cookies?",
        ]),
        ("Intermediate", "Pagination, Search & Server-Side Filtering API", "Add cursor/offset pagination, multi-column filtering, and database indexes for fast search endpoints.", [
            "Why does OFFSET pagination slow down on deep pages, and how does keyset/cursor pagination fix it?",
            "How do you use EXPLAIN ANALYZE in PostgreSQL to verify an index is actually being used?",
            "How do you debounce search inputs on the frontend to avoid overloading the API?",
        ]),
        ("Intermediate", "File Upload Pipeline & Validation (PDF/Images)", "Validate MIME types/magic bytes, enforce size caps, store files cleanly, and serve secure download links.", [
            "Why is checking the filename extension alone unsafe for uploaded files?",
            "How do you store uploaded files in stateless cloud hosts like Render or containers without losing uploads on restart?",
            "What HTTP headers prevent browsers from executing user-uploaded files inline?",
        ]),
        ("Intermediate", "Transactional Order/Booking Workflow with Locks", "Use atomic database transactions and row locks (`FOR UPDATE`) to avoid double-booking or race conditions.", [
            "What is a race condition in concurrent updates, and how does SELECT ... FOR UPDATE prevent it?",
            "Explain ACID properties in relational databases with a real example from your project.",
            "When would you choose idempotency keys for POST endpoints?",
        ]),
        ("Intermediate", "Automated Email & Webhook Notification Service", "Build an outbox-logged notification module with retry handling, templates, and delivery status tracking.", [
            "Why log outbound emails in an outbox table before/after calling an external mail provider?",
            "How do you prevent slow third-party email/API calls from blocking HTTP request handlers?",
            "How would you verify webhook authenticity using HMAC signatures?",
        ]),
        ("Intermediate", "Unit & Integration Testing Suite (Pytest + UI Tests)", "Write isolated unit tests with monkeypatched dependencies plus end-to-end API contract checks.", [
            "What is the difference between unit tests, integration tests, and end-to-end tests?",
            "How do you test endpoints that depend on databases or external APIs without hitting production services?",
            "What edge cases should you test on form inputs and authentication routes?",
        ]),
        ("Intermediate", "Role-Based Dashboard & Admin Audit Trail", "Separate Admin, Staff, and User views cleanly with scoped queries and action audit logging.", [
            "How do you enforce row-level authorization so a user cannot access another user's record by changing an ID in the URL (IDOR)?",
            "Why log sensitive admin actions (approvals, deletions, role changes) in an audit log?",
            "How would you structure shared layout components for different user roles in React?",
        ]),
        ("Intermediate", "Real-Time Polling / Live Notification Feed", "Build unread counters, incremental `?after=id` sync, and graceful offline/reconnect handling.", [
            "Compare short polling, incremental cursor polling, Server-Sent Events (SSE), and WebSockets.",
            "How do you prevent duplicate notifications across tabs or refreshes using persisted watermarks?",
            "What happens to UI memory/timers if an interval isn't cleaned up on component unmount?",
        ]),
        ("Advanced", "Rate Limiting, Input Sanitization & Security Hardening", "Protect auth/public forms with IP+account rate limits, honeypots, CORS policies, and security headers.", [
            "Why is sliding-window or token-bucket rate limiting preferred over naive fixed-window counters?",
            "Explain XSS, CSRF, and CORS—and how modern apps defend against each.",
            "What headers like X-Content-Type-Options and Cache-Control: no-store protect against?",
        ]),
        ("Advanced", "API Caching & External Feed Sync Worker", "Cache external API data in PostgreSQL with staleness checks, upserts, and background/cron sync.", [
            "How do `ON CONFLICT DO UPDATE` upserts keep synced external records idempotent?",
            "How do you avoid thundering-herd cache misses when a cache entry expires?",
            "Why separate cron sync endpoints with constant-time secret comparison (`hmac.compare_digest`)?",
        ]),
        ("Advanced", "Background Job Runner & Distributed Advisory Locks", "Run scheduled cleanup/report jobs safely across multiple worker instances using Postgres advisory locks.", [
            "Why would running multiple server workers duplicate scheduled jobs without an advisory or distributed lock?",
            "Compare in-process background threads vs external cron/queue workers (Celery/RQ/GitHub Cron).",
            "How do you ensure a background job is safe to re-run after a partial failure?",
        ]),
        ("Advanced", "Dynamic PDF Generation & Cryptographic Verification", "Generate structured A4 PDF documents/certificates with QR verification codes and tamper checks.", [
            "How does an XML/HTML-escaping guard prevent PDF generator crashes on user-supplied special characters?",
            "How do QR-verified certificates prevent forgery without exposing private user data?",
            "How would you stream large generated PDFs without exhausting server RAM?",
        ]),
        ("Advanced", "Performance Profiling, Bundle Optimization & Lazy Loading", "Measure query counts (N+1 detection), optimize SQL joins, and code-split heavy frontend routes.", [
            "What is the N+1 query problem and how do you eliminate it using SQL joins or batched `ANY(%s)` queries?",
            "How does React lazy/Suspense reduce initial bundle download time?",
            "Which browser DevTools metrics help diagnose slow initial page loads (LCP, INP, CLS)?",
        ]),
        ("Advanced", "CI Pipeline, Staging Parity & Zero-Downtime Migrations", "Write idempotent SQL migrations, automated CI test checks, environment validation, and health endpoints.", [
            "Why must schema migrations be backward-compatible during rolling deployments?",
            "What belongs in a `/api/health` readiness endpoint vs a simple liveness ping?",
            "How do you manage secrets safely across local `.env`, GitHub Actions, and cloud hosts?",
        ]),
        ("Advanced", "Observability, Structured Logging & Error Triage", "Add contextual request logging, error boundaries, and 500 alert hooks without leaking PII.", [
            "What details should be logged on a 500 error—and what sensitive fields must NEVER be logged?",
            "How do React Error Boundaries improve reliability compared to letting the entire tree crash?",
            "How would you trace a slow endpoint across frontend network tab, API logs, and PostgreSQL?",
        ]),
        ("Advanced", "Multi-Tenant / Workspace Architecture & Analytics Aggregations", "Build cohort metrics, completion rates, and CSV/JSON exports using optimized SQL aggregations.", [
            "Compare PostgreSQL `FILTER (WHERE ...)` and CTE aggregations vs fetching raw rows into Python.",
            "How do you sanitize CSV exports against CSV formula injection (`=`, `+`, `-`, `@`)?",
            "When should analytics be pre-aggregated vs computed live?",
        ]),
        ("Advanced", "Webhook Integration & Payment Verification Flow", "Verify third-party signed webhooks, handle idempotent state transitions, and reconcile pending records.", [
            "Why must payment confirmation rely on server-verified webhooks/signatures rather than frontend redirect callbacks?",
            "How do you handle out-of-order or retried webhook events cleanly?",
            "Explain timing-safe signature verification.",
        ]),
        ("Advanced", "System Architecture Review & Production Readiness Hardening", "Refactor duplicated modules, document API contracts, benchmark endpoints, and audit mobile accessibility.", [
            "How do you decide when to extract a shared helper vs keeping two features decoupled?",
            "Walk through how a single user click travels from DNS/TLS through React, Flask, Pool, and PostgreSQL.",
            "What would your bottlenecks be at 10x and 100x current traffic, and what would you scale first?",
        ]),
        ("Advanced", "Pre-Capstone API Gateway, Search Ranking & Accessibility Polish", "Implement ARIA labels, keyboard navigation, global search, and clean Swagger/API specs ahead of Capstone.", [
            "What keyboard/ARIA patterns make modals, tabs, and error banners screen-reader accessible?",
            "How do you version APIs cleanly without breaking existing clients?",
            "What trade-offs exist between monolith simplicity and microservices at an early-stage company?",
        ]),
    ],
    "capstone": {
        "title": "Final Week · Full-Stack Production Capstone Project",
        "deliverable": "Ship a complete end-to-end Full-Stack application (React UI + Authenticated REST API + PostgreSQL schema + Role Dashboards + Automated Tests + Live Deployment + Architecture README.md).",
        "interview_questions": [
            "Walk us through the end-to-end architecture of your capstone project and the hardest bug you solved.",
            "If this system had to handle 50,000 daily active users tomorrow, where would the database or backend break first and how would you fix it?",
            "Explain one major security decision and one database design trade-off you made in your capstone.",
        ],
    },
}

_FRONTEND = {
    "role": "Frontend Developer",
    "training_pairs": [
        {
            "title": "Week 1 · Training (2 Small Projects): Semantic HTML/CSS & Interactive JS",
            "mini_projects": [
                "Mini-Project 1: Responsive SaaS Feature Grid using semantic HTML5, CSS Grid/Flexbox, custom properties, and accessible contrast.",
                "Mini-Project 2: Interactive FAQ Accordion & Theme Switcher using vanilla JS, DOM state, and `localStorage`.",
            ],
            "interview_questions": [
                "Why use semantic tags (`<main>`, `<nav>`, `<article>`, `<button>`) instead of styled `<div>` elements?",
                "How does CSS specificity work and how do CSS custom properties help maintain light/dark themes?",
                "Explain the difference between `localStorage`, `sessionStorage`, and cookies.",
            ],
        },
        {
            "title": "Week 2 · Training (2 Small Projects): React Components & Controlled Forms",
            "mini_projects": [
                "Mini-Project 3: Reusable Filterable Card List in React with clean component composition and empty/loading states.",
                "Mini-Project 4: Multi-Field Validation Form in React with accessible inline error banners and live feedback.",
            ],
            "interview_questions": [
                "Compare controlled vs uncontrolled form inputs in React.",
                "Why are stable unique `key` props critical when rendering lists in React?",
                "How do `aria-live` and `role='alert'` improve form accessibility?",
            ],
        },
    ],
    "projects": [
        ("Basic", "Multi-Page SPA with Protected Routes & Auth State", "Build role-guarded routes using React Router, persistent tokens, and clean redirects.", [
            "How do protected route wrappers avoid flickering sensitive screens before auth loads?",
            "What is the difference between `<Link>`, `<NavLink>`, and `useNavigate()`?",
            "How do you handle 401 token expiry globally across all API calls?",
        ]),
        ("Basic", "Custom Hooks & Reusable Data Fetching Layer", "Extract `useFetch` and `useAction` hooks handling abort signals, busy flags, and error state.", [
            "Why extract repeated fetch/submit logic into custom hooks instead of copying `useState`/`useEffect`?",
            "How do you prevent stale async responses from overwriting newer searches (`alive` flag / `AbortController`)?",
            "Explain how closures inside `useEffect` can capture stale state.",
        ]),
        ("Intermediate", "Interactive Dashboard with Charts, Filters & Skeleton Loaders", "Create a responsive analytics view with animated counters, multi-filter pills, and skeleton states.", [
            "Why use `requestAnimationFrame` for UI animations instead of `setInterval`?",
            "How do you optimize expensive derived filtering with `useMemo` vs unnecessary memoization?",
            "How do skeleton loaders improve perceived performance and reduce CLS?",
        ]),
        ("Intermediate", "File Dropzone, Preview & Multipart Upload UX", "Build a drag-and-drop file uploader with size/extension validation and download helpers.", [
            "How do you create client-side PDF/file downloads using `Blob` and `URL.createObjectURL` without memory leaks?",
            "Why should `FormData` omit an explicit JSON `Content-Type` header when uploading files?",
            "How do you provide clear progress and validation errors for large uploads?",
        ]),
        ("Intermediate", "Accessible Modal, Bottom Dock & Mobile-First Layout", "Build keyboard-trapped sheets/modals (`Escape` to close, focus restoration) and a responsive mobile dock.", [
            "What makes a modal dialog accessible (`role='dialog'`, focus management, Escape handling)?",
            "How do you test responsive breakpoints cleanly without duplicating desktop & mobile business logic?",
            "Why avoid `overflow: hidden` bugs with sticky headers or safe-area insets on mobile?",
        ]),
        ("Intermediate", "Live Polled Chat & Notification Popups", "Implement unread message counts, optimistic UI updates, and dismissible notification toasts.", [
            "What are optimistic UI updates and how do you roll back cleanly if the server request fails?",
            "How do you keep scroll position smooth when new chat messages arrive?",
            "Explain memory-safe `setInterval` cleanup in React hooks.",
        ]),
        ("Intermediate", "Dynamic PDF / Resume Builder with Live Keyword Highlighting", "Build a multi-section editor that computes real-time keyword chips and downloads backend-rendered PDFs.", [
            "How do you keep large nested form state responsive without re-rendering unrelated panels?",
            "Compare client-side printing (`window.print()`) vs server-generated PDF downloads.",
            "How do you sanitize URLs and user inputs before rendering links in JSX?",
        ]),
        ("Advanced", "Frontend Testing Suite with Vitest & Testing Library", "Write component and user-flow smoke tests covering routing, forms, and role guards.", [
            "Why does React Testing Library encourage querying by role/label rather than CSS selectors or internal state?",
            "How do you mock `fetch`/API layers cleanly in frontend tests without masking real UI bugs?",
            "What user flows provide the highest ROI in smoke tests?",
        ]),
        ("Advanced", "Code Splitting, Bundle Analysis & Web Vitals Optimization", "Analyze Vite build chunks, lazy-load heavy admin views, and reduce main-thread JS work.", [
            "How does Vite tree-shaking and `React.lazy` shrink initial JS payloads?",
            "What causes Layout Shift (CLS) and how do explicit dimensions/skeletons fix it?",
            "Compare `useMemo` / `useCallback` costs vs benefits in real React apps.",
        ]),
        ("Advanced", "Offline Resilience, Error Boundaries & Caching Strategy", "Add route Error Boundaries, retry UX for offline requests, and clean cache-control headers.", [
            "What errors do React Error Boundaries catch—and what errors do they NOT catch (e.g. async event handlers)?",
            "How do `Cache-Control: immutable` on hashed assets and `no-store` on HTML work together?",
            "Design a retry UX pattern for flaky mobile connections.",
        ]),
    ],
    "capstone": {
        "title": "Final Week · Full Frontend & Connected API Capstone",
        "deliverable": "Ship a complete multi-role React web app connected to live backend APIs with responsive mobile UI, accessibility polish, automated Vitest smoke tests, production Vite build, and live deployment.",
        "interview_questions": [
            "Explain your React state architecture in this capstone—when did you keep state local vs lifted vs context?",
            "How did you measure and optimize bundle size, responsiveness, and accessibility across devices?",
            "Walk through how authentication, error handling, and route protection work end-to-end in your app.",
        ],
    },
}

_PYTHON_BACKEND = {
    "role": "Backend Developer (Python)",
    "training_pairs": [
        {
            "title": "Week 1 · Training (2 Small Projects): Python CLI Tools & Modular Packages",
            "mini_projects": [
                "Mini-Project 1: Log Analyzer CLI script parsing CSV/log files with dataclasses, typing, and clean exception handling.",
                "Mini-Project 2: In-Memory Bookmark Manager module with unit tests in `pytest` and PEP 8 structure.",
            ],
            "interview_questions": [
                "Explain the difference between lists, tuples, sets, and dicts in Python (including lookup time complexity).",
                "How do context managers (`with ...`) work under the hood (`__enter__`, `__exit__`)?",
                "What are Python decorators and how are they used in Flask routes (`@auth`)?",
            ],
        },
        {
            "title": "Week 2 · Training (2 Small Projects): Flask REST Basics & PostgreSQL Queries",
            "mini_projects": [
                "Mini-Project 3: Flask Blueprint API with JSON schema validation, custom `ApiError` handler, and `/health` endpoint.",
                "Mini-Project 4: PostgreSQL connection pool helper (`psycopg_pool`) executing parameterized CRUD queries.",
            ],
            "interview_questions": [
                "Why use a database connection pool instead of opening a new PostgreSQL connection on every request?",
                "How do Flask Blueprints organize large backend services cleanly?",
                "Explain `try/except/finally` and why swallowing broad `Exception` silently can hide critical bugs.",
            ],
        },
    ],
    "projects": [
        ("Basic", "RESTful CRUD Service with Input Validation & Error Mapping", "Enforce strict field lengths, regex checks, typed status codes, and clean JSON error envelopes.", [
            "Why validate and bound lengths/types at the API boundary before hitting PostgreSQL?",
            "Compare `PUT` vs `PATCH` semantics in REST APIs.",
            "How do custom JSON error handlers prevent leaking stack traces in production?",
        ]),
        ("Basic", "Relational Schema Design, Constraints & Indexes", "Model many-to-many tables, check constraints, unique partial indexes, and cascading deletes.", [
            "How does a partial unique index (`WHERE external_id IS NOT NULL`) solve optional external keys?",
            "When does adding too many indexes hurt write throughput?",
            "Explain normalization vs intentional denormalization in Postgres.",
        ]),
        ("Intermediate", "Authentication, Password Security & Email OTP Flow", "Implement salted hashing, expiring OTP tokens stored as SHA-256 hashes, and HMAC-protected resets.", [
            "Why hash OTPs and reset tokens in the database instead of storing them in plaintext?",
            "Why compare secret tokens with `hmac.compare_digest` instead of `==`?",
            "How do you rate-limit OTP and login endpoints by both IP and email?",
        ]),
        ("Intermediate", "Atomic Transactions & Concurrency Control", "Wrap multi-step state transitions in transactions with `FOR UPDATE` locking to eliminate race conditions.", [
            "What happens if two concurrent requests pass an application check simultaneously without `FOR UPDATE`?",
            "Explain PostgreSQL transaction isolation levels (Read Committed vs Serializable).",
            "How does a `with db.tx()` context manager handle commits and rollbacks automatically?",
        ]),
        ("Intermediate", "Secure Document Storage, PDF Extraction & Generation", "Validate uploads (`pypdf`), isolate storage backends (local vs Supabase Storage), and stream `reportlab` PDFs.", [
            "Why escape HTML/XML entities before passing user text into ReportLab Paragraphs?",
            "How do you abstract file storage so dev uses disk and production uses cloud object storage?",
            "How do you enforce upload limits safely before buffering huge files into memory?",
        ]),
        ("Intermediate", "External API Integration, Caching & Auto-Pruning Sync", "Ingest external JSON feeds cleanly, upsert via `ON CONFLICT`, and remove stale records safely.", [
            "How do you keep external API sync reliable when one upstream provider times out or returns partial data?",
            "Explain why partial failures must NOT wipe already-cached records for unaffected sources.",
            "Compare HTTP timeouts, retries, and circuit breakers.",
        ]),
        ("Intermediate", "Pytest Mocking, Fixtures & Fast Isolated Test Suites", "Test complex endpoints, mailers, and workflows in under 2 seconds using `monkeypatch` and Flask `test_client()`.", [
            "When should you mock a database layer vs run against a real test Postgres database?",
            "What makes a test flaky and how do deterministic clocks/seeds prevent flakiness?",
            "How do you test authorization boundaries (`401` vs `403` vs `409`) systematically?",
        ]),
        ("Advanced", "Background Cron Endpoints, Advisory Locks & Scheduler Workers", "Coordinate periodic batch jobs with PostgreSQL advisory locks (`pg_try_advisory_lock`) and idempotent runs.", [
            "How do PostgreSQL advisory locks prevent duplicate cron execution across multi-worker Gunicorn servers?",
            "What is the Outbox pattern for reliable email and webhook delivery?",
            "How do you make batch jobs safe against partial crashes mid-loop?",
        ]),
        ("Advanced", "SQL Query Optimization & N+1 Elimination", "Use `EXPLAIN ANALYZE`, lateral/aggregate joins, and batched lookups to keep endpoints under 50ms.", [
            "How do you detect and fix an N+1 query inside a Flask endpoint?",
            "Explain how `ANY(%s::bigint[])` batches lookups in PostgreSQL.",
            "Compare CTEs vs subqueries vs indexes for reporting endpoints.",
        ]),
        ("Advanced", "Production Deployment, Gunicorn Tuning & Observability", "Configure WSGI workers, proxy headers, rate-limit Redis fallback, health checks, and Sentry alerts.", [
            "Explain Gunicorn sync vs threaded workers and how worker count interacts with DB pool size.",
            "Why is `TRUST_PROXY` needed before trusting `X-Forwarded-For` for rate limits?",
            "Explain Python's GIL and when concurrency uses threads vs multiprocessing vs async.",
        ]),
    ],
    "capstone": {
        "title": "Final Week · Full Production Python Backend & Connected Web Capstone",
        "deliverable": "Deliver a production-ready Python/Flask full-stack system with PostgreSQL schema, auth/OTP security, PDF/upload services, background sync/cron worker, full pytest suite, and live cloud deployment.",
        "interview_questions": [
            "Trace how a request flows through Gunicorn, Flask middleware, Postgres connection pool, and SQL transaction.",
            "How did you prevent race conditions, SQL injection, and duplicate scheduled jobs in your capstone?",
            "If database CPU hits 95% in production, walk through your exact step-by-step investigation.",
        ],
    },
}

_DATA = {
    "role": "Data Analyst",
    "training_pairs": [
        {
            "title": "Week 1 · Training (2 Small Projects): Spreadsheet Cleaning & Descriptive KPIs",
            "mini_projects": [
                "Mini-Project 1: Clean a messy sales/applicant dataset (duplicates, null handling, date normalization, summary pivot tables).",
                "Mini-Project 2: 5-KPI Executive Summary Report (conversion rate, cohort pass rate, MoM growth, outlier flags).",
            ],
            "interview_questions": [
                "How do mean, median, and percentiles differ when evaluating skewed metrics like salary or response time?",
                "What data quality checks do you run before building any dashboard?",
                "Explain the difference between a left join and an inner join when combining two tables with missing matches.",
            ],
        },
        {
            "title": "Week 2 · Training (2 Small Projects): Core SQL Queries & Python/Pandas Exploration",
            "mini_projects": [
                "Mini-Project 3: Write 10 business SQL queries using `GROUP BY`, `HAVING`, `CASE WHEN`, and `COALESCE`.",
                "Mini-Project 4: Jupyter/Python script computing funnel drop-off percentages with `pandas`.",
            ],
            "interview_questions": [
                "What is the difference between `WHERE` and `HAVING` in SQL?",
                "Why can `COUNT(*)` and `COUNT(column_name)` return different numbers?",
                "How do you handle missing values in `pandas` without biasing downstream averages?",
            ],
        },
    ],
    "projects": [
        ("Basic", "Funnel & Conversion Analytics in SQL", "Track multi-stage conversion (Applied -> Tested -> Qualified -> Enrolled) with cohort breakdowns.", [
            "How do you avoid survivorship bias when computing conversion rates on recent cohorts?",
            "Explain SQL execution order (`FROM`, `WHERE`, `GROUP BY`, `HAVING`, `SELECT`, `ORDER BY`).",
            "How would you segment conversion by source channel or category?",
        ]),
        ("Basic", "Window Functions & Time-Series Retention Analysis", "Use `ROW_NUMBER()`, `RANK()`, `LAG()`, and rolling 7-day averages in PostgreSQL.", [
            "Compare `ROW_NUMBER()`, `RANK()`, and `DENSE_RANK()` when values tie.",
            "How do you compute week-over-week growth cleanly with `LAG()`?",
            "When is a rolling average better than raw daily counts?",
        ]),
        ("Intermediate", "Automated Python ETL Pipeline into PostgreSQL", "Extract CSV/JSON APIs, clean types, deduplicate with upserts, and log row counts cleanly.", [
            "What makes an ETL pipeline idempotent if it runs twice on the same day's data?",
            "How do you detect schema drift in upstream JSON/CSV files?",
            "Why validate row counts and null rates after loading?",
        ]),
        ("Intermediate", "Interactive KPI Dashboard & Drill-Down Reporting", "Design decision-focused charts (line, stacked bar, cohort heatmap) with clear narrative callouts.", [
            "How do you choose between a bar chart, line chart, scatter plot, and histogram?",
            "What makes an executive KPI dashboard actionable vs cluttered?",
            "How do you guard against misleading axes or Simpson's paradox?",
        ]),
        ("Intermediate", "Customer Segmentation & Cohort Retention Study", "Group users by activity/performance quartiles and quantify retention drivers.", [
            "Compare RFM segmentation with simple rule-based cohorts.",
            "Correlation vs causation: how would you test whether mentorship actually increases completion rates?",
            "How do you present statistical findings clearly to non-technical stakeholders?",
        ]),
        ("Advanced", "A/B Experiment Sizing, Hypothesis Testing & Anomaly Alerts", "Calculate sample sizes, p-values/confidence intervals, and build SQL threshold alerts.", [
            "Explain p-value and statistical power in plain business terms.",
            "What is peeking problem in A/B testing and how do you avoid false positives?",
            "How would you design an automated anomaly check on daily signups or email bounce rates?",
        ]),
    ],
    "capstone": {
        "title": "Final Week · End-to-End Analytics Warehouse, ETL & Live Dashboard Capstone",
        "deliverable": "Build a complete automated ETL pipeline + cleaned PostgreSQL analytical schema + SQL KPI layer + interactive dashboard + executive insights deck in GitHub with reproducible scripts.",
        "interview_questions": [
            "Walk through the end-to-end data pipeline of your capstone—from raw dirty inputs to executive KPIs.",
            "Tell us about a surprising insight your analysis uncovered and what business action it recommends.",
            "How would you scale your SQL queries if the raw events table grew from 50k rows to 500M rows?",
        ],
    },
}

_UIUX = {
    "role": "UI/UX Designer",
    "training_pairs": [
        {
            "title": "Week 1 · Training (2 Small Projects): Layout Grid, Typography & Audit",
            "mini_projects": [
                "Mini-Project 1: 8px spacing & typographic hierarchy system in Figma for desktop + mobile viewports.",
                "Mini-Project 2: Heuristic usability teardown of 1 real web form with 5 actionable UX fixes.",
            ],
            "interview_questions": [
                "How do visual hierarchy, whitespace, and scale guide a user's eye on a landing page?",
                "Name 3 of Nielsen's 10 usability heuristics with real UI examples.",
                "What WCAG AA contrast ratio is required for body text vs large headings?",
            ],
        },
        {
            "title": "Week 2 · Training (2 Small Projects): Wireframes & Interactive Component Library",
            "mini_projects": [
                "Mini-Project 3: Low-fidelity user flow + wireframes for Student Registration -> OTP -> Role Apply.",
                "Mini-Project 4: Reusable Figma button/input/card/badge states (default, hover, focus, disabled, error).",
            ],
            "interview_questions": [
                "When do you stay in low-fidelity wireframes instead of jumping straight into high-fidelity UI?",
                "Why design explicit focus, loading, empty, and error states for every component?",
                "How does Auto Layout in Figma help developers implement responsive CSS Flexbox?",
            ],
        },
    ],
    "projects": [
        ("Basic", "Mobile-First Navigation & Bottom Dock Information Architecture", "Design clear information hierarchy across desktop navbars and thumb-friendly mobile bottom navigation.", [
            "How do you decide which 4–5 items belong in a mobile bottom dock vs a 'More' sheet?",
            "What minimum touch-target size works cleanly on mobile screens?",
            "How do you avoid cognitive overload on a dashboard home screen?",
        ]),
        ("Basic", "Accessible Onboarding & Multi-Step Form UX", "Design zero-friction multi-step registration with inline validation, clear Back behavior, and microcopy.", [
            "Why split long forms into focused steps, and how should Back navigation behave?",
            "How do you write error messages that help users recover immediately instead of blaming them?",
            "How do you support both light and dark modes without losing contrast?",
        ]),
        ("Intermediate", "Design System Tokens & Responsive Component Spec", "Publish color/type/radius/elevation tokens mapped cleanly to CSS variables for engineering handoff.", [
            "What are semantic design tokens (`--ink`, `--card`, `--acc`) vs raw hex values?",
            "How do you run an effective Figma-to-frontend developer handoff?",
            "How do you handle long user-generated strings cleanly inside fixed-width cards?",
        ]),
        ("Intermediate", "User Research Interviews, Usability Testing & Iteration", "Run 5 moderated task-completion sessions, synthesize friction points, and ship a refined prototype.", [
            "How do you ask non-leading user research questions so participants don't just agree with you?",
            "Distinguish what users say they want vs what they actually struggle to do in testing.",
            "How do you prioritize UX fixes when engineering bandwidth is tight?",
        ]),
    ],
    "capstone": {
        "title": "Final Week · Full Product UX/UI Design System & Interactive Prototype Capstone",
        "deliverable": "Deliver a complete end-to-end UX case study + responsive Figma prototype (desktop & mobile) + token design system + usability test report in a public portfolio link.",
        "interview_questions": [
            "Walk through your capstone case study from problem framing and user flows to final UI trade-offs.",
            "Show one design you changed after usability feedback—what evidence convinced you?",
            "How do you collaborate with frontend developers when engineering constraints force scope cuts?",
        ],
    },
}

_MARKETING = {
    "role": "Digital Marketing",
    "training_pairs": [
        {
            "title": "Week 1 · Training (2 Small Projects): ICP Positioning & Keyword Research",
            "mini_projects": [
                "Mini-Project 1: Target Audience Persona & Value Proposition messaging doc for tech & commerce students.",
                "Mini-Project 2: Keyword cluster spreadsheet (25 high-intent long-tail keywords with search intent tags).",
            ],
            "interview_questions": [
                "How do informational, navigational, and transactional search intents shape landing page copy?",
                "What metrics matter most when judging whether a keyword is worth targeting for a newer site?",
                "How do you craft a clear hero headline and value proposition in under 10 words?",
            ],
        },
        {
            "title": "Week 2 · Training (2 Small Projects): On-Page SEO Audit & Social Content Calendar",
            "mini_projects": [
                "Mini-Project 3: Complete On-Page SEO checklist (title tags, meta descriptions, H1 hierarchy, internal links, schema) for 5 key pages.",
                "Mini-Project 4: 2-week LinkedIn/Instagram organic content calendar with hooks, CTAs, and UTM links.",
            ],
            "interview_questions": [
                "How do `<title>`, `<meta description>`, canonical URLs, JSON-LD, and `sitemap.xml` work together for SEO?",
                "Explain UTM parameters (`utm_source`, `utm_medium`, `utm_campaign`) and why consistent naming matters.",
                "Why focus on conversion rate alongside raw impressions/clicks?",
            ],
        },
    ],
    "projects": [
        ("Basic", "Landing Page Copy & Conversion Rate Optimization (CRO)", "Audit headline clarity, trust signals, CTA hierarchy, and mobile above-the-fold layout to boost apply rates.", [
            "What above-the-fold elements have the biggest impact on landing page conversion rate?",
            "How would you A/B test two CTA variations cleanly?",
            "What makes social proof believable vs generic?",
        ]),
        ("Basic", "Email Lifecycle & Drip Onboarding Sequences", "Draft a 5-step welcome, test-reminder, shortlist, and activation email sequence with clear subject lines.", [
            "What drives email open rates vs click-through rates, and how do you reduce spam/unsubscribe risk?",
            "How do you personalize transactional/onboarding emails effectively?",
            "Which metrics tell you an onboarding sequence is leaking users?",
        ]),
        ("Intermediate", "Full-Funnel Analytics, Attribution & Weekly Growth Report", "Track acquisition-to-application CAC, funnel drop-off stages, and channel ROI using UTM + GA4 data.", [
            "Compare first-touch vs last-touch attribution when students discover a brand on social and apply via Google Search.",
            "If traffic doubles but applications stay flat, what are your first 3 diagnostic checks?",
            "How do you summarize campaign experiments in a concise weekly executive report?",
        ]),
        ("Intermediate", "Performance Ad Campaign Plan & Creative Testing Matrix", "Structure Search/Social ad groups, negative keywords, ad variations, and CPA guardrails.", [
            "How do negative keywords save budget in Search campaigns?",
            "When do you pause an ad set vs iterate on the landing page?",
            "Explain CTR, CPC, CPA, and ROAS with a quick numerical example.",
        ]),
    ],
    "capstone": {
        "title": "Final Week · Full Growth & Multi-Channel Launch Campaign Capstone",
        "deliverable": "Ship a complete 30-day growth playbook: SEO keyword map, CRO landing audit, lifecycle email flows, UTM tracking sheet, social/ad creatives, and funnel KPI forecast in one shareable deck/repo.",
        "interview_questions": [
            "If given a limited budget to acquire 500 qualified student applications in 30 days, walk through your exact channel split.",
            "Which growth experiment in your capstone carries the highest expected impact vs effort, and why?",
            "How do you diagnose a drop in organic search clicks after a site update?",
        ],
    },
}

_HR = {
    "role": "HR & Operations",
    "training_pairs": [
        {
            "title": "Week 1 · Training (2 Small Projects): Job Descriptions & Screening Rubric",
            "mini_projects": [
                "Mini-Project 1: Standardized JD template + structured 5-criteria resume screening scorecard.",
                "Mini-Project 2: Candidate communication playbook (invite, test reminder, shortlist, polite rejection templates).",
            ],
            "interview_questions": [
                "Why use a structured scoring rubric when screening dozens of student resumes?",
                "What makes a job or internship description clear, inclusive, and realistic?",
                "Why is timely candidate communication—even on rejections—critical for employer branding?",
            ],
        },
        {
            "title": "Week 2 · Training (2 Small Projects): Interview Scheduling & Onboarding SOP",
            "mini_projects": [
                "Mini-Project 3: Zero-conflict interview slot coordination tracker and reminder checklist.",
                "Mini-Project 4: Day-1 New Intern Onboarding Checklist (access, mentor pairing, expectations, terms consent).",
            ],
            "interview_questions": [
                "How do you handle last-minute interviewer reschedules or candidate no-shows professionally?",
                "What information should a candidate receive BEFORE an interview slot?",
                "Why document Standard Operating Procedures (SOPs) for recurring operations?",
            ],
        },
    ],
    "projects": [
        ("Basic", "Hiring Funnel Tracker & SLA Bottleneck Audit", "Measure time-in-stage (Applied -> Tested -> Shortlisted -> Onboarded) and flag stalled cohorts.", [
            "Which 3 recruiting funnel metrics best indicate pipeline health?",
            "How do you reduce drop-off between assessment completion and offer acceptance?",
            "How do you handle sensitive candidate data (resumes, contact info) responsibly?",
        ]),
        ("Intermediate", "Mentor Capacity Planning & Cohort Allocation Model", "Balance batch sizes, weekly review loads, and onboarding schedules across available mentors.", [
            "How do you allocate cohorts fairly when mentors have varying capacity?",
            "What early warning signs show an intern is disengaging, and what process resolves it?",
            "How do you gather structured pulse feedback from students and mentors without survey fatigue?",
        ]),
        ("Intermediate", "Compliance, Offer Letters & Certificate Audit Workflow", "Verify consent records, completion criteria, offer references, and certificate issuance controls.", [
            "Why enforce objective completion gates before issuing a verified certificate?",
            "How do you handle edge-case disputes like late submissions or missed deadlines fairly?",
            "Describe how you improved an operational workflow using checklists or automation.",
        ]),
    ],
    "capstone": {
        "title": "Final Week · Full Talent Acquisition & Intern Operations Playbook Capstone",
        "deliverable": "Deliver an end-to-end HR Ops Handbook covering JD rubrics, automated comms templates, interview scheduling SOP, mentor capacity sheet, compliance checklist, and cohort KPI tracker.",
        "interview_questions": [
            "Walk through your end-to-end hiring & onboarding process—where can automation save ops hours safely?",
            "Tell us how you'd handle a conflict between a student and mentor over missed weekly deliverables.",
            "How would you scale onboarding from 20 interns/month to 200 interns/month cleanly?",
        ],
    },
}

_ROLE_MAP = {
    "full stack developer": _FULLSTACK,
    "software engineer intern": _FULLSTACK,
    "frontend developer": _FRONTEND,
    "backend developer (python)": _PYTHON_BACKEND,
    "data analyst": _DATA,
    "ui/ux designer": _UIUX,
    "digital marketing": _MARKETING,
    "hr & operations": _HR,
    "commerce intern": _MARKETING,
}


def _spec_for_role(role_title):
    low = (role_title or "").strip().lower()
    if low in _ROLE_MAP:
        return _ROLE_MAP[low]
    if "front" in low or "react" in low:
        return _FRONTEND
    if "python" in low or "back" in low:
        return _PYTHON_BACKEND
    if "data" in low or "analy" in low:
        return _DATA
    if "ui" in low or "ux" in low or "design" in low:
        return _UIUX
    if "market" in low or "growth" in low or "commerce" in low:
        return _MARKETING
    if "hr" in low or "operat" in low:
        return _HR
    return _FULLSTACK


def _sample_evenly(pool, count):
    """Pick `count` items evenly across Basic -> Intermediate -> Advanced (repeating/extending safely if needed)."""
    if count <= 0:
        return []
    if count <= len(pool):
        if count == 1:
            return [pool[0]]
        step = (len(pool) - 1) / (count - 1)
        seen, out = set(), []
        for i in range(count):
            idx = round(i * step)
            while idx in seen and idx + 1 < len(pool):
                idx += 1
            seen.add(idx)
            out.append(pool[idx])
        return out
    out = list(pool)
    idx = 0
    while len(out) < count:
        lvl, t, d, qs = pool[idx % len(pool)]
        out.append((lvl, f"{t} (Part {(len(out) // len(pool)) + 1})", d, qs))
        idx += 1
    return out


def build_role_weekly_plan(role_title, months=1):
    """Return a structured week-by-week plan tailored to role & duration."""
    m = int(months or 1)
    total_weeks = max(4, m * 4)
    training_weeks_count = 2 if m >= 4 else 1  # 1 & 3 months -> 1 wk training; 4 & 6 months -> 2 wks training
    spec = _spec_for_role(role_title)

    plan = []
    # Training weeks: 2 small mini-projects each week
    for wk in range(1, training_weeks_count + 1):
        pair = spec["training_pairs"][min(wk - 1, len(spec["training_pairs"]) - 1)]
        mini = pair["mini_projects"]
        desc = "Complete 2 small starter projects this week:\n1) " + mini[0] + "\n2) " + mini[1]
        plan.append({
            "week_no": wk,
            "phase": "training",
            "level": "Training (2 Mini Projects)",
            "title": pair["title"],
            "mini_projects": mini,
            "deliverable": desc,
            "interview_questions": pair["interview_questions"],
        })

    # Middle weekly projects: 1 progressive project per week (Basic -> Intermediate -> Advanced)
    middle_count = max(0, total_weeks - training_weeks_count - 1)
    picked = _sample_evenly(spec["projects"], middle_count)
    for offset, (lvl, title, deliv, qs) in enumerate(picked):
        wk = training_weeks_count + 1 + offset
        plan.append({
            "week_no": wk,
            "phase": "project",
            "level": f"{lvl} Weekly Project",
            "title": f"Week {wk} · {lvl}: {title}",
            "mini_projects": [],
            "deliverable": deliv,
            "interview_questions": qs,
        })

    # Final week: Full Stack / Full Complete Capstone Project
    cap = spec["capstone"]
    plan.append({
        "week_no": total_weeks,
        "phase": "capstone",
        "level": "Final Full Project",
        "title": f"Week {total_weeks} · {cap['title']}",
        "mini_projects": [],
        "deliverable": cap["deliverable"],
        "interview_questions": cap["interview_questions"],
    })
    return plan


def _insert_role_weekly_tasks(student_id, role_title, months, sd, created_by, dmod):
    plan = build_role_weekly_plan(role_title, months)
    made = 0
    for item in plan:
        wk = item["week_no"]
        unlock = sd + timedelta(days=(wk - 1) * 7)
        due = sd + timedelta(days=wk * 7 - 1)
        q_block = "\n".join(f"- {q}" for q in item["interview_questions"])
        desc = f"{item['deliverable']}\n\nInterview Questions from this Task:\n{q_block}"
        row = dmod.one(
            """insert into tasks (title, description, due_date, max_points, kind, created_by)
               values (%s, %s, %s, %s, 'training', %s) returning id""",
            (item["title"][:160], desc[:3500], due, 25 if item["phase"] == "capstone" else 10, created_by),
        )
        if not row:
            break
        dmod.run(
            "insert into task_assignments (task_id, student_id, unlock_date) values (%s, %s, %s) on conflict do nothing",
            (row["id"], student_id, unlock),
        )
        made += 1
    return made


def seed_student_weekly_tasks(student_id, role_title, months=1, start_date=None, created_by=None, db_mod=None):
    """Populate role-wise weekly tasks in `tasks` + `task_assignments` for a student (idempotent)."""
    import db as _db
    from core import today

    dmod = db_mod or _db
    if dmod.one("select 1 from task_assignments where student_id=%s limit 1", (student_id,)):
        return 0
    return _insert_role_weekly_tasks(student_id, role_title, months, start_date or today(), created_by, dmod)


def sync_role_tasks_for_student(student_id, role_title=None, months=None, db_mod=None):
    """Ensure an enrolled student has their role-wise weekly tasks directly assigned (replacing unstarted generic tasks)."""
    import db as _db
    from core import today

    dmod = db_mod or _db
    if dmod.one(
        """select 1 from task_assignments ta join tasks t on t.id=ta.task_id
           where ta.student_id=%s and (t.title ilike 'Week %%Training%%' or t.title ilike 'Week %%Final Week%%') limit 1""",
        (student_id,),
    ):
        return 0

    u = dmod.one("select id, email, mentor_id, start_date, training_days from users where id=%s", (student_id,))
    if not u:
        return 0
    app_row = dmod.one(
        """select role_applied, timeline_months from applications
           where user_id=%s or applicant_user_id=%s or lower(email)=lower(%s) order by id desc limit 1""",
        (student_id, student_id, u.get("email") or ""),
    )
    role = role_title or (app_row or {}).get("role_applied")
    if not role:
        return 0
    m = months or (app_row or {}).get("timeline_months") or max(1, round((u.get("training_days") or 30) / 30))

    dmod.run("delete from task_assignments where student_id=%s and status='pending'", (student_id,))
    return _insert_role_weekly_tasks(student_id, role, m, u.get("start_date") or today(), u.get("mentor_id"), dmod)

