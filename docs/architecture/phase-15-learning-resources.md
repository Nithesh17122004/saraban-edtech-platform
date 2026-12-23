# Phase 15 — Learning materials and resources

Faculty and teachers can publish learning materials for the school class/subject/section or college course offering assigned to them. Institution administrators can manage resources within their tenant. Students see only published resources attached to their active/current enrolments.

Resources support either an uploaded file or an external HTTP/HTTPS learning link. Uploads support PDF, Office documents, text/Markdown, images, MP4, MP3 and ZIP files up to 100 MB. Every resource can include a title, description and optional syllabus document, unit and topic reference. Resources are tenant-scoped and use the configured Django storage backend (local storage by default; S3-compatible storage when configured).

## API
- GET/POST /api/learning-resources/
- GET/PATCH/DELETE /api/learning-resources/{id}/
- GET /api/learning-resources/{id}/download/ (uploaded files only)

All endpoints require bearer-token authentication and the X-Institution-Slug tenant header. Faculty/teachers can publish only to their own assigned teaching classes or course offerings. Students can read published resources for active/current enrolments only. This phase is the learning resource repository; it does not add timetable, messaging, payments, analytics or AI features.
