# Phase 4 — College and university academic structure

## Included in this milestone

- Departments with institution-scoped department codes.
- Programmes linked to departments, including certificate, diploma, undergraduate, postgraduate and doctoral award types.
- Semesters linked to programmes and academic years, with a unique current-semester rule per programme and year.
- Course catalogue with credits and descriptions.
- Faculty profiles linked to authenticated accounts with active teacher/faculty membership.
- Campus student profiles linked to authenticated accounts with active student membership.
- Course offerings that link a course, semester, optional faculty member and section.
- Course enrolments with status and grade fields.
- Institution-scoped REST APIs and Django admin management.
- Tests for creation, cross-institution reference rejection and tenant-filtered listing.

## API routes

All routes require a Bearer token and the `X-Institution-Slug` header. The authenticated user must have an active membership in the selected institution.

- `/api/campus/departments/`
- `/api/campus/programmes/`
- `/api/campus/semesters/`
- `/api/campus/courses/`
- `/api/campus/faculty/`
- `/api/campus/students/`
- `/api/campus/course-offerings/`
- `/api/campus/course-enrollments/`

## Scope notes

The APIs provide the academic data foundation. Student/faculty self-service pages, timetable scheduling, attendance, marksheets, fee management, outcome mapping and detailed academic analytics are later features. Production onboarding still requires invitation/approval flows, verified email, audit logging and security review.
