# Phase 9 — Assessment review and grading

## Included

- Institution-scoped staff review endpoint for submitted assessment attempts.
- Staff can inspect submitted responses, question prompts, selected options, and per-question mark limits.
- Teachers and institution administrators can award partial or full marks to short-answer responses.
- Review validates answer ownership, prevents duplicate grading rows, enforces each question's maximum marks, and requires every short-answer response to be graded before closing the review.
- Final attempt score is recalculated from all objective and manually graded answers.
- Students cannot access staff review endpoints.
- Automated tests cover successful manual grading and student access denial.

## API

All endpoints require a Bearer token and the X-Institution-Slug header.

- GET /api/assessment-attempts/{attempt_id}/review/ — staff-only response review list.
- POST /api/assessment-attempts/{attempt_id}/review/ — grade short answers.

Example request:

```json
{ "answers": [{ "answer_id": "ANSWER_UUID", "awarded_marks": "4.00" }] }
```

Every short-answer response must be included in the review request. Marks must be between zero and the configured question marks. Objective answers remain auto-graded.

## Verification

Phase 9 is complete only after migration consistency, database migrations, Django checks, backend tests and both frontend builds pass in GitHub Actions.