# Saraban EdTech Platform

A multi-tenant education platform with two institution-facing products:
- **SchoolEngage** — for schools.
- **CampusEngage** — for colleges and universities.

Saraban retains ownership of the platform source code and intellectual property. Institutions will receive a separately defined licence to use the hosted product.

## Week 1 foundation

This repository contains the initial monorepo scaffold:
- Django REST backend and health endpoint
- Separate React + Vite frontends for SchoolEngage and CampusEngage
- PostgreSQL and Redis local services
- Docker Compose development environment
- GitHub Actions backend and frontend checks

## Local prerequisites

- Docker Desktop with Compose
- Git
- Node.js 20+ and npm (only if running frontends outside Docker)
- Python 3.12 (only if running backend outside Docker)

## Start the development environment

1. Copy environment defaults:

   ```bash
   cp .env.example .env
   ```

2. Start services:

   ```bash
   docker compose up --build
   ```

3. Open:
   - SchoolEngage: http://localhost:5173
   - CampusEngage: http://localhost:5174
   - Backend health: http://localhost:8000/api/health/
   - PostgreSQL: localhost:5432
   - Redis: localhost:6379

The first run builds containers and installs dependencies. Stop with `docker compose down`. Use `docker compose down -v` only when you intentionally want to delete local database data.

## Architecture principles

- Every institution-owned record must be scoped to an institution.
- Never trust a client-supplied institution ID without checking the authenticated user's membership.
- Passwords must be stored only as secure password hashes; never store plaintext credentials.
- Store structured academic data in PostgreSQL and large uploads (such as syllabus PDFs) in object storage in production.
- Use Redis for caching, transient coordination and future real-time features, not as the system of record.
- Do not promise a 7,000-user concurrency capacity until representative load tests pass.

## Project layout

```text
apps/
  school-web/       SchoolEngage React application
  college-web/      CampusEngage React application
backend/
  config/           Django project configuration
  institutions/     Institution and tenancy foundation
infrastructure/
  docker/           Container build files
docs/
  architecture/     Architecture and delivery notes
.github/workflows/  CI checks
```

## Current status

Week 1 is a foundation scaffold, not a production-ready application. Phase 2 authentication and membership foundations have been added: email-based accounts, bearer-token login/logout, institution roles, and membership-checked tenant context. Automated verification of the Phase 2 migration and backend tests is pending. Phase 3 school management foundations have also been added: academic years, classes, sections, subjects, teacher/student profiles, class-subject assignments and student enrolments, all scoped by institution. The two generated-index migration mismatches were corrected and CI subsequently passed migration consistency, database migrations, Django checks, backend account/school tests, and both frontend builds. The SchoolEngage and CampusEngage screens now include responsive role-preview dashboard shells for administrators, teachers/faculty and students; these are UI previews, not yet fully connected production workflows. Institution approval, email verification, production token lifecycle, college workflows, AI features, hosting and load testing remain later milestones.
