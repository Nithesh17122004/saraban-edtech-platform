# Phase 5 — Syllabus and academic-material documents

## Included

- Tenant-owned syllabus PDF records for schools, colleges and universities.
- School mappings to a class and subject.
- Campus mappings to a programme, course and semester.
- PDF-only validation using both file extension and PDF signature.
- Maximum upload size of 20 MB.
- Original filename and file size metadata.
- Per-institution file paths using UUID-based stored filenames.
- Authenticated, institution-scoped PDF download endpoint.
- Institution administrators and teachers/faculty can upload and update; active institution members can list and download.
- Tests for valid upload/download, invalid PDF content and cross-institution mapping rejection.

## API

All endpoints require a Bearer token and the `X-Institution-Slug` header.

- `GET /api/syllabi/documents/` — list active documents for the selected institution.
- `POST /api/syllabi/documents/` — upload a PDF using multipart form data.
- `GET /api/syllabi/documents/{id}/` — retrieve document metadata.
- `GET /api/syllabi/documents/{id}/download/` — download the PDF.
- `PATCH /api/syllabi/documents/{id}/` — update metadata or replace the PDF.
- `DELETE /api/syllabi/documents/{id}/` — soft-delete the document record; the stored file is retained for controlled retention and backup handling.

For a school upload, provide `target_type=school`, `academic_year`, `school_class`, `subject`, `title` and `file`. For a campus upload, provide `target_type=campus`, `academic_year`, `programme`, `course`, `semester`, `title` and `file`.

## Storage and production readiness

Development uploads use Django's local filesystem media storage under the backend media directory. The institution ID is included in the storage path and stored filenames are random UUIDs. Production deployment must configure private S3-compatible object storage, signed/authorized downloads, malware scanning, backup lifecycle, retention/deletion rules and monitoring. Do not expose the media directory as a public static directory in production.

## Verification

Phase 5 is complete only after CI passes migration consistency, database migration, Django checks, all backend tests and both frontend builds. Real device/browser usability and production storage testing remain part of later acceptance testing.
