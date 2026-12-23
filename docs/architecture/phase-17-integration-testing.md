# Phase 17 — Integration testing and hardening

## Scope
Phase 17 validates the faculty coursework and learning-resource APIs introduced in Phases 14–15 and the school/college dashboard integration from Phase 16.

## Changes
- Added API regression coverage for enrolled-student coursework visibility, file submission, faculty grading, tenant isolation, published-resource visibility, authenticated downloads and external-link publication.
- Corrected school and college dashboard option labels to match the live serializer fields: school sections expose `class_name`; course offerings expose `course_code`, `course_title` and `semester_label`. School subject/class labels are resolved against the classes and subjects endpoints.
- Retained the existing API routes and Bearer token plus institution-slug authentication contract.

## Verification
Run from the backend directory:
```bash
python manage.py test coursework learning_resources
python manage.py check
```
The repository CI workflow also builds both dashboard applications and runs backend checks. These tests exercise the API with Django's test client; a live deployment smoke test with institution-specific accounts and configured storage remains necessary before production rollout.
