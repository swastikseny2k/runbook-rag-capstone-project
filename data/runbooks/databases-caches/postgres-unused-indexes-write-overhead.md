# PostgreSQL Unused Indexes Adding Write Overhead

## Overview
Indexes that are never used still slow down every insert, update, and delete, and they consume disk and memory. Writes slow as tables grow, and the cost is easy to miss.

**Severity:** SEV4 (planned cleanup), SEV3 if write latency is breaching SLOs
**Service:** PostgreSQL tables with heavy write traffic

## Symptoms
- Write latency rising on a busy table while reads stay flat
- Index sizes are larger than the table itself
- Monitoring shows indexes with zero scans over a long period

## Prerequisites
- `psql` access with `pg_monitor` privileges
- Review of the application's query patterns before dropping anything

## Diagnosis
1. List indexes never scanned since statistics were last reset:
   ```bash
   psql "$DATABASE_URL" -c "SELECT schemaname, relname, indexrelname, idx_scan, pg_size_pretty(pg_relation_size(indexrelid)) AS size
     FROM pg_stat_user_indexes WHERE idx_scan = 0 ORDER BY pg_relation_size(indexrelid) DESC LIMIT 20;"
   ```
2. Check when statistics were last reset, so you know how long the observation covers:
   ```bash
   psql "$DATABASE_URL" -c "SELECT stats_reset FROM pg_stat_database WHERE datname = current_database();"
   ```
3. Confirm the index is not used for a unique or foreign key constraint:
   ```bash
   psql "$DATABASE_URL" -c "SELECT indexrelname FROM pg_stat_user_indexes i JOIN pg_index x ON x.indexrelid = i.indexrelid WHERE i.idx_scan = 0 AND (x.indisunique OR x.indisprimary);"
   ```

## Remediation
- **Index confirmed unused over a full business cycle:** drop it without blocking writes:
  ```bash
  psql "$DATABASE_URL" -c "DROP INDEX CONCURRENTLY IF EXISTS <index-name>;"
  ```
- **Index used only by a rare report:** keep it, but document the owner and the report that uses it.
- **Index on a rarely used query shape:** consider a partial index that covers only the rows the query needs.

**Verify:**
```bash
psql "$DATABASE_URL" -c "SELECT count(*) FROM pg_stat_user_indexes WHERE relname = '<table>';"
```
The count should drop by the number of removed indexes, and write latency should improve over the following day.

## Rollback
Recreate the index from its definition, saved before dropping:
```bash
psql "$DATABASE_URL" -c "CREATE INDEX CONCURRENTLY <index-name> ON <table> (<columns>);"
```
Save each index definition with `pg_get_indexdef` before dropping it.

## Escalation
- **Owner:** database team, with the owning application team signing off
- **Page when:** write latency SLOs are breached and unused indexes are the suspected cause
- **Escalate to the owning team** before dropping any index used by a reporting or batch job
