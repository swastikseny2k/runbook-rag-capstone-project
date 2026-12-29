# PostgreSQL Backup Restore Failure

## Overview
A scheduled backup job fails, or a restore from backup does not complete. Without a valid backup, recovery options after data loss are limited.

**Severity:** SEV2 for a failed backup run, SEV1 if a restore is needed for an active incident
**Service:** PostgreSQL backups (pg_dump, pg_basebackup, WAL archiving, or managed snapshots)

## Symptoms
- Backup job exits non-zero, or the backup catalog has no successful run in 24 hours
- Restore fails with `invalid archive`, `could not find WAL`, or `disk full`
- Restored database fails consistency checks

## Prerequisites
- Access to the backup storage bucket or snapshot service
- Permission to create a restore target in a non-production environment
- Access to the backup job logs

## Diagnosis
1. Check the most recent backup job status and error:
   ```bash
   kubectl -n <namespace> get jobs -l app=pg-backup --sort-by=.metadata.creationTimestamp | tail -5
   kubectl -n <namespace> logs job/<latest-backup-job> --tail=100
   ```
2. Confirm the backup object exists and has a reasonable size:
   ```bash
   aws s3 ls s3://<backup-bucket>/postgres/ --recursive | sort | tail -5
   ```
3. Verify WAL archiving is current on the primary:
   ```bash
   psql "$DATABASE_URL" -c "SELECT last_archived_wal, last_archived_time, failed_count FROM pg_stat_archiver;"
   ```
4. For a dump file, check that it is readable:
   ```bash
   aws s3 cp s3://<backup-bucket>/postgres/<file>.dump - | pg_restore --list > /dev/null && echo OK
   ```

## Remediation
- **Backup job failed on storage permissions:** fix the IAM role for the backup job, then rerun it:
  ```bash
  kubectl -n <namespace> create job --from=cronjob/pg-backup pg-backup-manual-$(date +%s)
  ```
- **Archiving failing:** check the `archive_command` and the storage credentials, then force a WAL switch to test:
  ```bash
  psql "$DATABASE_URL" -c "SELECT pg_switch_wal();"
  ```
- **Restore fails for lack of space:** restore into a larger volume, or restore to a temporary instance and copy only what is needed.
- **Restore test:** always restore into an isolated instance first:
  ```bash
  pg_restore --dbname="$RESTORE_URL" --no-owner --jobs=4 <file>.dump
  ```

**Verify:**
```bash
psql "$RESTORE_URL" -c "SELECT count(*) FROM <critical-table>;"
```
Row counts should match the source within the expected time gap, and the latest backup should show a successful run.

## Rollback
Restores are not applied to production until verified. If a restore was applied in error, follow the point-in-time recovery procedure with the incident commander. Keep the original data directory until the restored copy is confirmed.

## Escalation
- **Owner:** database team
- **Page when:** no successful backup has run for 24 hours, or a restore is needed for an active incident
- **Escalate to the incident commander before any production restore**
