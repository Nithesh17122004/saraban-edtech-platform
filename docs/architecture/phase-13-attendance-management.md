# Phase 13 — Attendance management

## Delivered
- Tenant-scoped attendance sessions for school sections and college course offerings.
- Daily attendance statuses: present, absent, late and excused.
- Staff bulk marking with enrollment validation and duplicate prevention.
- Staff session close action and student-only personal attendance summary.
- Audit fields for the staff member who marked each record and its last update time.
- Database constraints prevent duplicate sessions per target/date and duplicate student records per session.

## API
- `GET/POST /api/attendance/sessions/`
- `GET/PATCH /api/attendance/sessions/{id}/`
- `POST /api/attendance/sessions/{id}/mark/` with `{"records":[{"student_id":"...","status":"present","note":"..."}]}`
- `POST /api/attendance/sessions/{id}/close/`
- `GET /api/attendance/my-summary/` (student memberships)

All endpoints require a bearer token and `X-Institution-Slug`. Staff can create, mark and close sessions; students can only see sessions in which they have a recorded entry and their own summary. School attendance uses the current academic year; college attendance uses active course enrollments.

## Operational notes
The API is implemented and covered by backend API tests. The dashboard navigation's Attendance destination is still a placeholder; the next frontend integration step should connect the register and summary screens to these endpoints. Production deployment should run migrations before enabling the feature.
