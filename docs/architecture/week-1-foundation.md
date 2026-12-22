# Week 1 — Foundation architecture

## Product boundaries

SchoolEngage and CampusEngage are separate user experiences backed by a shared platform. The initial implementation uses two independently built React applications and one Django API.

## Tenant model

The initial domain model introduces an Institution entity with a stable UUID, unique slug, institution type and active status. Future tenant-owned tables must carry an institution relationship. API authorization must derive permitted institutions from the authenticated user's memberships; a request parameter alone must never grant access.

Before customer data is introduced, implement and test tenant scoping across every queryset, background job, export and file access path. Consider PostgreSQL row-level security as defence in depth after the application authorization model is established.

## Data storage

- PostgreSQL: users, institutions, academic structures, questions, attempts, results and metadata.
- Object storage: syllabus PDFs, attachments, generated exports and media in production.
- Redis: cache, short-lived coordination and future WebSocket channel layer.
- Background workers: AI generation, bulk imports and report generation.

Do not store passwords in plaintext. Use Django's password hashing and later enforce a suitable production password hasher and account security policy.

## Scale and reliability

A target of approximately 7,000 simultaneous users requires realistic load testing. Test login bursts, quiz joining, answer submission, autosave, report generation and tenant fairness. Define p95 latency and error-rate objectives before accepting a production capacity claim. Use connection pooling, indexes, caching and horizontally scaled application instances as measured evidence requires.

## Delivery gates

A weekly milestone is not production-ready until migrations, automated checks, security review, backup/restore checks and staging verification pass. The current Week 1 scaffold is for local development only.
