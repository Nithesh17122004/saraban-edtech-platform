# Phase 11 — Configurable file storage

## Goal

Keep uploaded syllabus and future learning files independent from the database host's filesystem. The application can run with local disk storage today and switch to an S3-compatible object store later without changing upload model code.

## Included

- Local filesystem storage remains the default and requires no storage subscription.
- Optional S3-compatible storage through django-storages and boto3.
- Configuration is environment-driven; no credentials are committed.
- Private-by-default object access: signed download URLs are enabled and public ACLs are not assigned.
- Startup fails with a clear configuration error if S3 mode is selected without its required bucket, endpoint and credentials.
- File overwrite is disabled to avoid silently replacing an existing upload.

## Local mode (default)

Set `MEDIA_STORAGE_BACKEND=local`. Uploaded files are stored under `MEDIA_ROOT` (default: `backend/media`). In Docker, mount a persistent volume at the selected path. This consumes the host's physical storage and is not a way to create extra capacity.

## S3-compatible mode

Set `MEDIA_STORAGE_BACKEND=s3` and provide:

- `S3_BUCKET_NAME`
- `S3_ACCESS_KEY_ID`
- `S3_SECRET_ACCESS_KEY`
- `S3_ENDPOINT_URL`
- Optional `S3_REGION_NAME` (defaults to `auto`)
- Optional `S3_ADDRESSING_STYLE` (defaults to `path`; check provider compatibility)

This supports S3-compatible providers and self-hosted systems such as MinIO. Keep the bucket private, restrict credentials to the required bucket, rotate credentials, and use TLS endpoints. Never commit secrets or put storage credentials in frontend environment variables.

## About a free 20 TB target

This phase does not provision 20 TB. No software setting, bucket, or database can create physical capacity. Free cloud quotas are much smaller than 20 TB and may have bandwidth, file-size, inactivity, or account restrictions. Do not combine multiple free personal accounts as a production storage pool: it is fragile, difficult to secure, and may violate provider terms.

To reach 20 TB without a recurring storage subscription, Saraban would need access to at least 20 TB of actual disks across a server/NAS or a trusted institution's existing storage infrastructure. Include redundancy and independent backups, so usable capacity will be lower than raw disk capacity. A self-hosted MinIO deployment can expose that capacity through an S3-compatible API, but MinIO does not add disk space.

## Production safeguards before real student uploads

- Configure TLS, private bucket policies, and least-privilege credentials.
- Set provider-side lifecycle and quota alerts where available.
- Add upload size/type validation, malware scanning, audit logs, and per-institution quotas.
- Back up object data separately from PostgreSQL and test restores.
- Do not assume object storage is a backup; use a second independent copy.
- Review the provider's actual pricing and free-tier terms before enabling a cloud account.

## Verification boundary

CI can verify dependencies, Django settings, migrations, and application tests. It cannot prove a real bucket, NAS, 20 TB capacity, provider account, or production backup has been provisioned.
