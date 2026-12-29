# PostgreSQL High CPU Utilization

## Overview
A PostgreSQL instance is using most of its CPU, usually because of expensive queries, many concurrent connections, or a missing index. Query latency rises and timeouts follow.

**Severity:** SEV1 if the primary is saturated and user-facing requests fail, SEV2 otherwise
**Service:** Primary PostgreSQL database

## Symptoms
- CPU above 85% for more than 10 minutes on the primary
- Application timeouts and rising p99 query latency
- `pg_stat_activity` shows many active sessions in the same query

## Prerequisites
- `psql` access with a role that can read `pg_stat_activity` (for example `pg_monitor`)
- Access to the database host metrics or the cloud metrics console

## Diagnosis
1. List the longest-running active queries:
   ```bash
   psql "$DATABASE_URL" -c "SELECT pid, now() - query_start AS runtime, state, left(query, 120) AS query
     FROM pg_stat_activity WHERE state = 'active' ORDER BY runtime DESC LIMIT 15;"
   ```
2. Group active sessions by query to find the repeated culprit:
   ```bash
   psql "$DATABASE_URL" -c "SELECT count(*), left(query, 100) FROM pg_stat_activity
     WHERE state = 'active' GROUP BY query ORDER BY count(*) DESC LIMIT 10;"
   ```
3. Check the top queries by total time (requires `pg_stat_statements`):
   ```bash
   psql "$DATABASE_URL" -c "SELECT calls, round(total_exec_time) AS total_ms, round(mean_exec_time,1) AS mean_ms, left(query,100)
     FROM pg_stat_statements ORDER BY total_exec_time DESC LIMIT 10;"
   ```
4. Check the execution plan for the worst query:
   ```bash
   psql "$DATABASE_URL" -c "EXPLAIN (ANALYZE, BUFFERS) <paste-query-here>;"
   ```

## Remediation
- **Runaway query:** cancel it, then fix the application or query:
  ```bash
  psql "$DATABASE_URL" -c "SELECT pg_cancel_backend(<pid>);"
  ```
- **Missing index:** create it without blocking writes:
  ```bash
  psql "$DATABASE_URL" -c "CREATE INDEX CONCURRENTLY idx_<table>_<column> ON <table> (<column>);"
  ```
- **Connection storm:** cap connections at the pooler (for example PgBouncer) and terminate idle sessions:
  ```bash
  psql "$DATABASE_URL" -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity
    WHERE state = 'idle' AND now() - state_change > interval '10 minutes' AND pid <> pg_backend_pid();"
  ```

**Verify:**
```bash
psql "$DATABASE_URL" -c "SELECT count(*) FROM pg_stat_activity WHERE state = 'active';"
```
CPU should fall below 70%, and p99 latency should return to baseline.

## Rollback
Dropping a `CONCURRENTLY` index is safe if it causes problems:
```bash
psql "$DATABASE_URL" -c "DROP INDEX CONCURRENTLY IF EXISTS idx_<table>_<column>;"
```
Redeploy the previous application version if a recent release introduced the query.

## Escalation
- **Owner:** the database team, with the owning application team for query changes
- **Page when:** the primary is above 90% CPU for 5 minutes, or user-facing errors start
- **Escalate to the application owner when:** a single endpoint or job generates the load
