# Phase 3 — School management foundation

## Included

- Institution-owned academic years, with one current year per institution.
- School classes and sections, including section capacity and room.
- Institution-owned subject catalogue.
- Teacher and student profiles linked to accounts that hold the corresponding active institution membership.
- Class-to-subject assignments with an optional teacher.
- Student enrolments by academic year and section, with roll-number uniqueness.
- Tenant-scoped REST API endpoints and admin registration.
- Automated API tests for tenant-scoped listing, class creation, cross-institution relation rejection, academic-year creation and subject creation.

## API routes

All routes below require a Bearer token and the `X-Institution-Slug` header. The authenticated user must have an active membership in that institution.

- `/api/school/academic-years/`
- `/api/school/classes/`
- `/api/school/sections/`
- `/api/school/subjects/`
- `/api/school/teachers/`
- `/api/school/students/`
- `/api/school/class-subjects/`
- `/api/school/enrollments/`

Authenticated institution members can read these records. Institution administrators and teachers can currently create, update and delete them. Role-specific restrictions for each operation, parent/student read views, bulk import, attendance and timetable workflows are later refinements.

## Data protection notes

- Every school record is linked to an institution.
- Querysets are filtered by the institution resolved from the authenticated user's active membership.
- Related class, subject, teacher, student, academic-year and section references are checked against the active institution.
- Unique constraints prevent duplicate class codes, subject codes, admission numbers, employee codes and roll numbers within their relevant institution scope.
- Student guardian contact fields are stored as personal data; production access controls, retention rules, encryption and audit logging must be completed before real student data is onboarded.

## Verification status

Do not mark Phase 3 complete until GitHub Actions confirms migration consistency, database migration, backend tests and both frontend builds. Phase 2 CI verification also remains a required checkpoint. Local end-to-end testing is intentionally deferred until the planned final testing stage.
