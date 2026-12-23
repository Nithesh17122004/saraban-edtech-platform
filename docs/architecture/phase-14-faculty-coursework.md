# Phase 14 — Faculty-assigned coursework

Coursework tasks are independent of quizzes. Faculty assign work to their own school class subject/section or college course offering, map it to a syllabus PDF and identify the unit/topic, provide instructions and set an exact submission date/time.

Faculty can attach reference files, choose late-submission policy and maximum marks, review/download student files, then grade with written feedback. Students see published tasks for their active enrollments and upload one file (PDF, Office document, ZIP, text or image; maximum 25 MB). Replacements are possible before grading and subject to the deadline policy.

## API
- GET/POST /api/coursework/assignments/
- GET/PATCH /api/coursework/assignments/{id}/
- GET/POST /api/coursework/assignments/{id}/submit/ (multipart file)
- GET /api/coursework/submissions/
- GET /api/coursework/submissions/{id}/download/
- POST /api/coursework/submissions/{id}/grade/ (marks_awarded, feedback)
- GET /api/coursework/assignments/{id}/download-attachment/

All endpoints require bearer-token authentication and X-Institution-Slug. Teacher assignment creation is limited to their mapped teaching class/subject or faculty-owned course offering. Students only see work for active enrollments. The module does not use quiz questions or quiz scoring.
