# PostgreSQL Disk Filling from WAL Growth

## Overview
The `pg_wal` directory is growing rapidly and filling the disk. Usually a replication slot or failing archive command is preventing old WAL files from being removed.

**Severity:** SEV1 when the disk will fill within hours, because PostgreSQL stops accepting writes when it runs out of space
**Service:** PostgreSQL primary

## Symptoms
- Disk usage on the database volume climbs steadily
- `pg_wal` directory size far exceeds `max_wal_size`
- Logs show `could not write to file "pg_wal/...": No space left on device`

## Prerequisites
- `psql` access with `pg_monitor` privileges
- Shell access to the database host

## Diagnosis
1. Check disk usage and the WAL directory size:
   ```bash
   df -h /var/lib/postgresql
   du -sh /var/lib/postgresql/*/main/pg_wal
   ```
2. Check replication slots, which can hold WAL back:
   ```bash
   psql "$DATABASE_URL" -c "SELECT slot_name, active, pg_size_pretty(pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)) AS retained FROM pg_replication_slots;"
   ```
3. Check archiving status:
   ```bash
   psql "$DATABASE_URL" -c "SELECT last_failed_wal, last_failed_time, failed_count FROM pg_stat_archiver;"
   ```
4. Check for a long-running transaction that holds back cleanup:
   ```bash
   psql "$DATABASE_URL" -c "SELECT pid, now()-xact_start AS age, left(query,80) FROM pg_stat_activity WHERE xact_start IS NOT NULL ORDER BY age DESC LIMIT 5;"
   ```

## Remediation
- **Inactive replication slot:** drop it if the consumer is gone and approved for removal:
  ```bash
  psql "$DATABASE_URL" -c "SELECT pg_drop_replication_slot('<slot-name>');"
  ```
- **Archive command failing:** fix the archive destination (storage credentials, full bucket, or permissions), then WAL will be removed after it is archived.
- **Temporary space needed:** add volume space online if your platform supports it, and then fix the root cause.

**Verify:**
```bash
df -h /var/lib/postgresql
psql "$DATABASE_URL" -c "SELECT count(*) FROM pg_ls_waldir();"
```
Free space should be increasing, and the WAL file count should fall back toward `max_wal_size`.

## Rollback
Dropping a replication slot cannot be undone, and the consumer must be rebuilt from a base backup. Do not drop a slot without confirming its consumer is retired.

## Escalation
- **Owner:** database team
- **Page immediately when:** free disk space is under 10%, or writes have stopped
- **Escalate to the owner of the replication consumer** before dropping any slot
