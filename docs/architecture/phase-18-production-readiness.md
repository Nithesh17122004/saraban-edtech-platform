# Phase 18 — Production readiness and security hardening

## Security configuration
- Production mode now rejects the unsafe development secret, secrets shorter than 50 characters, empty host allowlists and wildcard hosts.
- Production hostnames, browser CORS origins and CSRF trusted origins are environment-configurable.
- HTTPS redirect, secure session/CSRF cookies, HSTS, MIME-sniffing protection, frame denial and referrer policy are configured for non-debug deployments.
- HSTS duration, subdomain and preload behaviour can be tuned explicitly; enable preload only after validating every subdomain.
- PostgreSQL connection lifetime and optional SSL mode are configurable.

## Required production environment
Set at minimum:
- `DJANGO_DEBUG=false`
- `DJANGO_SECRET_KEY`: unique random secret, at least 50 characters
- `DJANGO_ALLOWED_HOSTS`: comma-separated exact API hostnames
- `DJANGO_CORS_ALLOWED_ORIGINS`: comma-separated exact HTTPS frontend origins
- `DJANGO_CSRF_TRUSTED_ORIGINS`: comma-separated HTTPS origins when admin/session-based browser POSTs are used
- PostgreSQL credentials and `POSTGRES_SSLMODE=require` when required by the database provider
- `MEDIA_STORAGE_BACKEND=s3` plus the S3-compatible credentials for durable multi-instance uploads

## CI coverage
The backend workflow now runs tests for attendance, coursework and learning resources in addition to the previously covered apps, and continues to build both frontend applications.

## Deployment cautions
- Do not enable HSTS preload until all subdomains are HTTPS-only and the domain owner intentionally opts in.
- `MEDIA_STORAGE_BACKEND=local` is suitable only for a single persistent host with durable disk backups. Ephemeral hosting or multiple API instances require shared object storage.
- Configure the hosting platform's trusted proxy to set `X-Forwarded-Proto`; do not expose the application directly to untrusted proxy headers.
- Keep database ports private and rotate all secrets outside source control.
- CI is not a substitute for a staging smoke test, backup/restore drill, dependency review or representative load test.
