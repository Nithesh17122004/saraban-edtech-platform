# Phase 10 — Self-hosted PostgreSQL database

## Goal

Run the platform's primary database on hardware controlled by Saraban, without a managed database or cloud database subscription. PostgreSQL is open-source; the database software itself has no per-GB or per-user licence fee.

## Included in this phase

- A separate Docker Compose deployment file for PostgreSQL 16.
- A persistent named Docker volume so container recreation does not remove database files.
- Loopback-only port binding by default; no public database exposure.
- Health checks and restart policy.
- A configurable database environment template.
- Compressed logical backup and guarded restore scripts.
- A local retention policy for backup files.

## Start the database

1. Copy `.env.database.example` to `.env.database`.
2. Set a unique, long random `POSTGRES_PASSWORD`. Do not commit `.env.database`.
3. Start PostgreSQL with `docker compose --env-file .env.database -f docker-compose.database.yml up -d`.
4. Check readiness with `docker compose --env-file .env.database -f docker-compose.database.yml ps`.
5. For a backend running on the same host, set `POSTGRES_HOST=127.0.0.1`, `POSTGRES_PORT=5432` and matching database credentials.

## Separate physical database machine

- Install Docker Engine and Compose on a dedicated Linux machine.
- Keep PostgreSQL on a private LAN address or private VPN network. Do not expose TCP/5432 directly to the public internet.
- Change `DB_BIND_ADDRESS` to that machine's private interface address only after configuring firewall rules to allow the application host alone.
- Set the backend `POSTGRES_HOST` to the private address and require TLS when traffic crosses an untrusted network.
- Keep the database machine patched, monitored, physically secured and on a UPS where possible.

## Backups and recovery

- Run `scripts/db-backup.sh` daily using cron or systemd timer.
- Keep at least one additional copy on a separate physical disk or another machine. A backup on the same disk is not disaster recovery.
- Test restores regularly using `CONFIRM_RESTORE=YES scripts/db-restore.sh /path/to/file.dump` against a test database first.
- The included retention setting defaults to 14 days. Adjust `RETENTION_DAYS` and backup capacity to your recovery needs.
- For point-in-time recovery and high availability, add WAL archiving and a standby server as a later operations milestone.

PostgreSQL's `pg_dump` produces a consistent logical backup while the database is in use; cluster-wide and point-in-time recovery require additional backup design. See the PostgreSQL backup documentation.

## Honest zero-cost boundary

- PostgreSQL, Docker and these scripts do not require a database licence payment.
- No cloud database bill is required when the database runs on owned hardware.
- The hardware, electricity, broadband, UPS, replacement disks and backup media are not free.
- Storage capacity is limited by the disks physically installed. To provide 1 TB, 5 TB or more, buy or reuse that capacity; no software creates free physical storage.
- If the database machine or internet connection is off, remote institutions cannot reach the service. Home/office internet may also use CGNAT or dynamic IP, so use a private VPN rather than exposing the database port.
- One physical machine is a single point of failure. Do not treat a single local disk as safe production storage for student records.

## Production readiness still required

This deployment profile is a self-hosting foundation, not a claim of production readiness. Before storing real student records, configure TLS, host firewalling, secret management, OS patching, monitoring, tested off-device backups, restore drills, access logging, and a documented incident/recovery procedure.