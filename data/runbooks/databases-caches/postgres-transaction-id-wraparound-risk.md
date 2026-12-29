# PostgreSQL Transaction ID Wraparound Risk

## Overview
A database is approaching the transaction ID (XID) limit. If it is not vacuumed in time, PostgreSQL shuts down to protect data. This is one of the most serious PostgreSQL failure modes.

**Severity:** SEV1 when the wraparound warning appears, SEV2 when it is projected within 30 days
**Service:** PostgreSQL primary

## Symptoms
- Log warnings: `WARNING: database "<db>" must be vacuumed within <n> transactions`
- Monitoring shows `age(datfrozenxid)` approaching 2 billion
- Autovacuum is running but not finishing on the oldest tables

## Prerequisites
- `psql` access as a superuser or the table owner
- Approval for a maintenance-window `VACUUM` if needed

## Diagnosis
1. Check the age of each database:
   ```bash
   psql "$DATABASE_URL" -c "SELECT datname, age(datfrozenxid) AS xid_age FROM pg_database ORDER BY xid_age DESC;"
   ```
2. Find the oldest tables:
   ```bash
   psql "$DATABASE_URL" -c "SELECT relname, age(relfrozenxid) AS xid_age FROM pg_class WHERE relkind IN ('r','m') ORDER BY xid_age DESC LIMIT 10;"
   ```
3. Check whether a long transaction or a replication slot is holding back the cleanup horizon:
   ```bash
   psql "$DATABASE_URL" -c "SELECT pid, backend_xmin, now()-xact_start AS age FROM pg_stat_activity WHERE backend_xmin IS NOT NULL ORDER BY age DESC LIMIT 5;"
   ```
4. Check autovacuum activity on the oldest table:
   ```bash
   psql "$DATABASE_URL" -c "SELECT relname, last_autovacuum, vacuum_count FROM pg_stat_user_tables WHERE relname = '<oldest-table>';"
   ```

## Remediation
- **Long transaction holding the horizon:** end it with approval, or fix the application.
- **Run an aggressive freeze on the oldest table:**
  ```bash
  psql "$DATABASE_URL" -c "VACUUM (FREEZE, VERBOSE) <oldest-table>;"
  ```
- **Autovacuum throttled:** remove the throttle for the table while the freeze runs:
  ```bash
  psql "$DATABASE_URL" -c "ALTER TABLE <oldest-table> SET (autovacuum_vacuum_cost_delay = 0);"
  ```

**Verify:**
```bash
psql "$DATABASE_URL" -c "SELECT datname, age(datfrozenxid) FROM pg_database;"
```
The age should fall steadily, and the warning should stop appearing in the logs.

## Rollback
Restore the default cost delay after the freeze finishes:
```bash
psql "$DATABASE_URL" -c "ALTER TABLE <oldest-table> RESET (autovacuum_vacuum_cost_delay);"
```

## Escalation
- **Owner:** database team
- **Page immediately when:** the wraparound warning appears in the logs
- **Escalate to the incident commander if the database is within 10 million transactions of the limit**
