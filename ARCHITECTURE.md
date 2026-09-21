# Company Management & Project Operations Platform — Architecture (Phase 1)

## 1. Scope confirmed

A combined public company website + private ERP-style dashboard covering employees,
projects, clients, services, tasks, daily work reporting, attendance, leave, documents,
timelines, audit logs, reports, and a public portfolio driven by the same internal data.
Core principle: **every unit of work is traceable** — employee → project → task → daily
work → hours → files → timeline → audit trail.

## 2. Gaps / risks identified before building (and how they're handled)

| Risk | Resolution |
|---|---|
| Attendance double check-in | Unique constraint `(employee_id, date)` on `attendance`; check-in blocked if today's row already has a `check_in_time` and no `check_out_time`. |
| Deleting historical records loses traceability | Soft delete (`deleted_at`) on `employees`, `projects`, `tasks`, `clients`, `comments`. Daily work, attendance, audit logs, timeline are append-only (never deleted). |
| Public portfolio leaking private data | `projects.is_public` and `services.is_public` flags gate a dedicated public read-model; public API endpoints filter `is_public = true AND status = 'completed'` and only ever select a whitelisted column set — private fields (budget, internal notes, client contact info) are never joined into public responses. |
| N:N relationships (employee↔project, project↔service) | Proper join tables `project_members` (with role-on-project, join/leave dates) and `project_services`, not comma-separated fields. |
| Task/daily-work orphaned across project | `daily_work_updates.task_id` is nullable (work can be logged against a project without a specific task) but `project_id` is required and must match the task's project when both are set — enforced in the service layer. |
| Audit log spam vs. usefulness | Only mutating actions on business entities (status changes, assignment changes, role changes, deletes) are logged, not every read. Stored as `old_value`/`new_value` JSON diffs, not full snapshots. |
| Role explosion in permission checks | Central permission matrix (below) enforced via a single FastAPI dependency (`require_permission(resource, action)`) rather than scattered `if role ==` checks. |
| Password/secret leakage | All secrets via env vars, never committed; `.env.example` only; password hashes via `passlib[bcrypt]`; JWT secrets separate for access/refresh. |
| Scalability of "search everything" | Phase 1 ships per-table indexed `ILIKE` search fanned out server-side; documented upgrade path to Postgres full-text (`tsvector`) once data volume warrants it. |

## 3. Technology stack

- **Frontend:** Next.js 14 (App Router) + TypeScript + Tailwind CSS + shadcn/ui + React Hook Form + Zod + Recharts + Lucide icons
- **Backend:** Python 3.11 + FastAPI + Pydantic v2 + SQLAlchemy 2.0 (async) + Alembic
- **Database:** PostgreSQL (Neon in production, local Postgres/Docker in dev)
- **Auth:** JWT access + refresh tokens, bcrypt password hashing, RBAC
- **Files:** Cloudinary
- **Deploy:** Vercel (frontend) / Render (backend) / Neon (DB) / Cloudinary (files) / Cloudflare (DNS)

## 4. High-level architecture

```
Public Website ──┐
                  ├─→ Next.js (App Router) ──→ REST (fetch, JWT in httpOnly cookie) ──→ FastAPI ──┬─→ PostgreSQL (SQLAlchemy/Alembic)
Private Dashboard┘                                                                                └─→ Cloudinary (files)
```

Backend layering: `api/` (routing + request validation only) → `services/` (business
logic, permission checks, audit logging) → `repositories/` (SQLAlchemy queries) →
`models/` (ORM). Routes never talk to the DB directly.

## 5. Database schema (core tables)

```
users              (id, email UNIQUE, password_hash, role, is_active, last_login_at, created_at, updated_at)
employees          (id, user_id FK→users UNIQUE, employee_code UNIQUE, full_name, photo_url, phone,
                     designation, department_id FK→departments, manager_id FK→employees NULL,
                     skills TEXT[], joining_date, employment_status, bio,
                     created_at, updated_at, deleted_at)
departments        (id, name UNIQUE, description)

clients            (id, name, company, industry, email, phone, website, country, address,
                     description, status, notes, created_at, updated_at, deleted_at)

services           (id, name, slug UNIQUE, description, category, technologies TEXT[],
                     pricing, status, is_public, created_at, updated_at)

projects           (id, name, slug UNIQUE, client_id FK→clients, description, project_type,
                     start_date, expected_end_date, actual_end_date, budget, priority, status,
                     manager_id FK→employees, technologies TEXT[], requirements, notes,
                     is_public, created_at, updated_at, deleted_at)
project_services   (project_id FK→projects, service_id FK→services, PK(project_id, service_id))
project_members    (id, project_id FK→projects, employee_id FK→employees, role_on_project,
                     joined_at, left_at NULL, UNIQUE(project_id, employee_id, joined_at))

tasks              (id, project_id FK→projects, title, description, assigned_to FK→employees NULL,
                     created_by FK→employees, priority, status, start_date, due_date, completed_date,
                     estimated_hours, actual_hours, created_at, updated_at, deleted_at)

daily_work_updates (id, employee_id FK→employees, project_id FK→projects, task_id FK→tasks NULL,
                     work_date, description, hours_worked, status, progress_percentage,
                     blockers, notes, created_at, updated_at)

attendance         (id, employee_id FK→employees, work_date, check_in_time, check_out_time,
                     total_minutes, status, notes, created_at, updated_at,
                     UNIQUE(employee_id, work_date))

leave_requests     (id, employee_id FK→employees, leave_type, start_date, end_date, reason,
                     status, reviewed_by FK→employees NULL, reviewed_at, created_at, updated_at)

documents          (id, file_name, file_type, file_url, cloudinary_public_id, uploaded_by FK→employees,
                     entity_type, entity_id, is_public, created_at)

comments           (id, entity_type, entity_id, author_id FK→employees, content,
                     created_at, updated_at, deleted_at)

project_timeline   (id, project_id FK→projects, event_type, title, description, event_date,
                     created_by FK→employees NULL, created_at)

audit_logs         (id, user_id FK→users NULL, action, entity_type, entity_id,
                     old_value JSONB, new_value JSONB, created_at)

notifications      (id, user_id FK→users, type, title, message, is_read, entity_type, entity_id,
                     created_at)
```

Indexes: FK columns; `(employee_id, work_date)` on attendance/daily_work; `(project_id, status)`
on tasks; `(status, is_public)` on projects; `slug` uniques; `(entity_type, entity_id)` on
documents/comments/timeline/audit_logs.

`entity_type`/`entity_id` pairs are used for polymorphic attachment (documents, comments,
timeline, audit log) instead of one FK column per entity type, keeping the schema from
exploding as more attachable entities are added.

## 6. Role/permission matrix (enforced server-side, not just hidden in UI)

| Resource | ADMIN | HR | MANAGER | EMPLOYEE | INTERN |
|---|---|---|---|---|---|
| Employees | CRUD all | CRUD all | Read team | Read self | Read self |
| Projects | CRUD all | Read | CRUD own/assigned | Read assigned | Read assigned |
| Clients | CRUD | Read | Read | — | — |
| Services | CRUD | Read | Read | Read | Read |
| Tasks | CRUD all | Read | CRUD within own projects | Update own (status/hours) | Update own |
| Daily work | Read all | Read all | Read team's | CRUD own | CRUD own |
| Attendance | Read all | Read all, edit corrections | Read team | CRUD own (check-in/out) | CRUD own |
| Leave requests | Approve/reject all | Approve/reject all | Approve/reject team | Create/view own | Create/view own |
| Documents | Full | Read/upload | Read/upload within project | Read/upload own uploads | Read/upload own uploads |
| Audit logs | Read | — | — | — | — |
| Reports | All | HR reports | Team/project reports | Own reports | Own reports |
| Public portfolio | Manage | — | Propose (needs admin publish) | — | — |
| System settings | Full | — | — | — | — |

Implemented as one dependency: `require_permission("projects", "update")` checked against
a static matrix + row-level ownership check (e.g. "is this employee's own record / own
team / own project").

## 7. API surface (representative — full CRUD per resource)

```
POST   /api/auth/login | /refresh | /logout | GET /api/auth/me

GET/POST      /api/employees            GET/PUT/DELETE /api/employees/{id}
GET/POST      /api/departments
GET/POST      /api/clients              GET/PUT/DELETE /api/clients/{id}
GET/POST      /api/services             GET/PUT/DELETE /api/services/{id}
GET/POST      /api/projects             GET/PUT/DELETE /api/projects/{id}
POST/DELETE   /api/projects/{id}/members
POST/DELETE   /api/projects/{id}/services
GET           /api/projects/{id}/timeline
GET           /api/projects/{id}/history        # full rollup: team, tasks, hours, docs
GET/POST      /api/tasks                GET/PUT/DELETE /api/tasks/{id}
GET/POST      /api/daily-work
GET           /api/attendance           POST /api/attendance/check-in | /check-out
GET/POST      /api/leave-requests       PUT /api/leave-requests/{id}/review
POST          /api/documents/upload     GET /api/documents?entity_type=&entity_id=
GET           /api/reports/employee/{id} | /project/{id} | /company
GET           /api/audit-logs
GET           /api/notifications
GET           /api/search?q=

# Public (no auth, read-only, filtered to is_public=true)
GET /api/public/services
GET /api/public/projects  | /api/public/projects/{slug}
GET /api/public/team
```

## 8. Repository layout

```
Company Management/
├── ARCHITECTURE.md
├── README.md
├── backend/
│   ├── app/
│   │   ├── main.py  config.py  database.py
│   │   ├── api/        (routers, thin)
│   │   ├── models/     (SQLAlchemy)
│   │   ├── schemas/    (Pydantic)
│   │   ├── services/   (business logic, permissions, audit)
│   │   ├── repositories/
│   │   ├── auth/        (jwt, password, deps, permissions matrix)
│   │   └── utils/
│   ├── alembic/
│   ├── tests/
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── app/  (public site + /login + /dashboard/*)
    ├── components/  lib/  hooks/  types/
    ├── middleware.ts
    └── .env.example
```

## 9. Build order (as the brief specifies — no big-bang build)

1. **Foundation** (this session): repo scaffold, Postgres models + Alembic, JWT auth,
   role dependency, base Next.js app with Tailwind/shadcn, login flow, dashboard shell.
2. **Core modules**: employees, clients, services, projects, project members, tasks.
3. **Employee operations**: attendance, daily work, file uploads, activity feed.
4. **Management**: reports, project timeline/history, audit logs, notifications.
5. **Public website**: home/about/services/portfolio/case studies/team/contact.
6. **Production hardening**: rate limiting, CORS, tests, seed data, deployment configs.

Proceeding with Phase 1 (this doc, committed) → Phase 2 (foundation) now.
