# PostgreSQL Failed Migration Holding a Lock

## Overview
A schema migration started but stopped or hung while holding an `ACCESS EXCLUSIVE` lock. Every other query on the table queues behind it, so the application stops responding.

**Severity:** SEV1 if the locked table is on a critical path
**Service:** PostgreSQL and the migration tool (Flyway, Liquibase, Alembic, or equivalent)

## Symptoms
- Queries on one table hang, and the application times out
- `pg_locks` shows a waiting queue behind a single `AccessExclusiveLock`
- Migration job shows as failed, or still running long after its expected duration

## Prerequisites
- `psql` access with privileges to terminate sessions
- Access to the migration tool's history table and job logs
- Approval from the migration owner before cancelling a migration

## Diagnosis
1. Find blocked and blocking sessions:
   ```bash
   psql "$DATABASE_URL" -c "SELECT blocked.pid AS blocked_pid, blocking.pid AS blocking_pid,
     left(blocking.query,100) AS blocking_query, now()-blocking.query_start AS blocking_runtime
     FROM pg_stat_activity blocked
     JOIN pg_stat_activity blocking ON blocking.pid = ANY(pg_blocking_pids(blocked.pid))
     WHERE blocked.wait_event_type = 'Lock';"
   ```
2. Confirm the blocking session is the migration:
   ```bash
   psql "$DATABASE_URL" -c "SELECT pid, application_name, state, left(query,200) FROM pg_stat_activity WHERE pid = <blocking_pid>;"
   ```
3. Check the migration tool's history table for the state of the run:
   ```bash
   psql "$DATABASE_URL" -c "SELECT * FROM flyway_schema_history ORDER BY installed_rank DESC LIMIT 5;"
   ```

## Remediation
- **Migration stuck and approved to stop:** cancel the query first. Terminate only if cancel does not work.
  ```bash
  psql "$DATABASE_URL" -c "SELECT pg_cancel_backend(<blocking_pid>);"
  psql "$DATABASE_URL" -c "SELECT pg_terminate_backend(<blocking_pid>);"
  ```
- **Migration rewrites a large table:** plan it again using concurrent or online techniques (for example adding a column with a default in two steps, or `CREATE INDEX CONCURRENTLY`).
- **Set lock timeouts on future migrations** so they fail fast instead of blocking everything:
  ```bash
  psql "$DATABASE_URL" -c "ALTER ROLE migrator SET lock_timeout = '5s';"
  ```

**Verify:**
```bash
psql "$DATABASE_URL" -c "SELECT count(*) FROM pg_stat_activity WHERE wait_event_type = 'Lock';"
```
The count should be zero, and the blocked application queries should complete.

## Rollback
If the migration was partially applied, reverse it with the migration tool's undo script, or a hand-written compensating migration. Check the schema matches what the application expects before reopening traffic.

## Escalation
- **Owner:** the team that owns the migration
- **Page when:** a lock blocks production queries for more than 2 minutes
- **Escalate to the database team before terminating** any session that holds a lock on a critical table
