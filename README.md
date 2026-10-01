# Company Management & Project Operations Platform

See [ARCHITECTURE.md](ARCHITECTURE.md) for the full system design (schema, roles, API,
build phases). This README covers local setup.

## Status

**All 7 build phases are complete** (see ARCHITECTURE.md for the phase breakdown):

- PostgreSQL schema for 18 entities (SQLAlchemy models + `contact_messages`), Alembic-managed
- JWT auth (access + refresh), bcrypt hashing, a central role/permission matrix enforced server-side, login rate-limiting
- Full CRUD for Employees, Departments, Clients, Services, Projects (+ members, +services, +timeline, +history rollup), Tasks
- Attendance (check-in/out with business-hours + half-day logic), Daily Work reporting with file uploads (Cloudinary), a team activity feed
- Leave Requests (submit/approve/reject/cancel), in-app Notifications (task assignment, project assignment, leave review), an admin Audit Log viewer, and Reports (company-wide, per-employee, per-project)
- The public website (`/`, `/about`, `/services`, `/projects`, `/projects/[slug]`, `/case-studies`, `/team`, `/contact`) — driven by the same database via read-only `/api/public/*` endpoints that strictly exclude private fields (budget, internal notes, client contact info), plus a real, rate-limited contact form
- Admin Settings page: Departments, Users & Roles, Contact Messages
- Security hardening: secure HTTP headers, rate limiting on login/refresh/contact, `/docs` disabled in production, a global exception handler that never leaks stack traces
- A pytest suite covering login, role permissions/authorization, employee creation, project creation, task assignment and the "employees can only touch their own task's status" rule, check-in/check-out (including the no-double-check-in rule), daily work submission, and project history — runs against a real Postgres database
- GitHub Actions CI (`.github/workflows/ci.yml`): backend tests against a Postgres service container, frontend typecheck + build
- A `render.yaml` blueprint for the backend and a seed-data cleanup script (`scripts/clear_seed_data.py`, dry-run by default)
- Next.js dashboard: sidebar nav for every module above, a notification bell, role-aware views, loading/error boundaries
- Auth is proxied through Next.js route handlers (`app/api/auth/*`) so JWTs live in httpOnly cookies and are never exposed to browser JS

**Known gaps / next steps**: token revocation is stateless (no blocklist — a logged-out token stays valid until it expires); Cloudinary uploads need real credentials to work; no CSV/PDF export on reports yet; no automated frontend tests (Playwright/Cypress) — only backend pytest coverage.

## Prerequisites

- Node.js 18+
- Python 3.11+
- A PostgreSQL 16 database — any of:
  - Docker: `docker compose up -d` (starts Postgres on `localhost:5432`, see `docker-compose.yml`)
  - A local PostgreSQL install
  - A [Neon](https://neon.tech) database (works for local dev too — just point `DATABASE_URL` at it)

## Backend setup

```bash
cd backend
python -m venv .venv
.venv/Scripts/activate        # Windows
pip install -r requirements.txt
cp .env.example .env          # fill in DATABASE_URL, JWT secrets, Cloudinary keys
alembic revision --autogenerate -m "init schema"
alembic upgrade head
python -m scripts.seed        # optional: creates demo admin + employees + a sample project
uvicorn app.main:app --reload --port 8000
```

Demo admin login after seeding: `admin@company-management.dev` / `ChangeMe123!` — change immediately,
this is seed data only (see `scripts/seed.py`).

API docs: http://localhost:8000/docs

Run tests (needs a reachable Postgres via `TEST_DATABASE_URL` or `DATABASE_URL`):

```bash
pytest
```

## Frontend setup

```bash
cd frontend
npm install
cp .env.example .env.local    # BACKEND_URL should point at the FastAPI server
npm run dev
```

App: http://localhost:3000 — public home at `/`, login at `/login`, dashboard at `/dashboard`.

## Environment variables

See `backend/.env.example` and `frontend/.env.example`. Never commit real `.env` files —
both are already covered by `.gitignore`.

## Removing seed/demo data before going live

```bash
cd backend
python -m scripts.clear_seed_data          # dry run — reports what it would delete
python -m scripts.clear_seed_data --yes    # actually deletes it
```

## Deployment

Frontend → Vercel · Backend → Render · Database → Neon · Files → Cloudinary · DNS → Cloudflare.

1. **Database (Neon)**: create a project, copy its connection string as `DATABASE_URL`
   (`postgresql+asyncpg://...`).
2. **Backend (Render)**: this repo includes `backend/render.yaml` — in Render, "New +" →
   "Blueprint", point it at this repo. It runs `alembic upgrade head` on every deploy and
   starts `uvicorn`. Set `DATABASE_URL`, `CLOUDINARY_*`, and `FRONTEND_URL` (the Vercel URL,
   for CORS) in the Render dashboard — `JWT_SECRET`/`JWT_REFRESH_SECRET` are auto-generated.
   Set `ENVIRONMENT=production` (already in the blueprint) to disable `/docs` and enable HSTS.
3. **Frontend (Vercel)**: import the repo, set the project's Root Directory to `frontend`.
   Set `BACKEND_URL` to the deployed Render URL.
4. **DNS (Cloudflare)**: point your domain at Vercel for the frontend; if using a custom API
   subdomain, point it at Render and update `NEXT_PUBLIC_API_URL`/`BACKEND_URL` accordingly.

CI (`.github/workflows/ci.yml`) runs backend tests against a throwaway Postgres container and
a frontend typecheck + build on every push/PR to `main`.

### Alternative: self-hosted on a VPS (e.g. Hostinger)

If you're running this on a VPS that already hosts other sites/email, use `docker-compose.prod.yml`
to keep it fully isolated — every container port is bound to `127.0.0.1` only, so nothing here is
reachable from the internet except through your existing nginx as a reverse proxy on new subdomains.
This never touches existing nginx server blocks, mail (Postfix/Dovecot), or other databases.

1. Copy `.env.production.example` to `.env.production` and fill in real values (never commit it —
   already in `.gitignore`).
2. `docker compose --env-file .env.production -f docker-compose.prod.yml up -d --build`
3. Add DNS A records for `app.yourcompany.com` and `api.yourcompany.com` pointing at the VPS IP.
4. Copy `deploy/nginx-company-management.conf.example` to a **new** file in
   `/etc/nginx/sites-available/` (don't edit existing site configs), update the domain names, symlink
   it into `sites-enabled`, then `sudo nginx -t && sudo systemctl reload nginx`.
5. `sudo certbot --nginx -d app.yourcompany.com -d api.yourcompany.com` — certbot only touches the
   domains you list, existing certs are untouched.
### CI/CD deployment test

   `git add README.md`
    `git commit -m "Test automatic deployment"`
`git push origin main`
CI/CD automatic deployment test.
