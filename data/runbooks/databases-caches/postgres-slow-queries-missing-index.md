# PostgreSQL Slow Queries from a Missing Index

## Overview
A query runs slowly because it scans large portions of a table. The fix is usually an index, but the index must be created without blocking production writes.

**Severity:** SEV3 for a background report, SEV2 if a user-facing endpoint is slow
**Service:** PostgreSQL and the application that issues the query

## Symptoms
- p95 latency for an endpoint rises sharply after a data growth milestone
- Slow-query log shows repeated queries with `Seq Scan` on a large table
- `pg_stat_statements` lists the query with a high mean execution time

## Prerequisites
- `psql` access with `pg_monitor` privileges
- Permission to create indexes on the target table
- A staging copy of the database to test the index on, if available

## Diagnosis
1. Find the slowest queries by mean time:
   ```bash
   psql "$DATABASE_URL" -c "SELECT calls, round(mean_exec_time) AS mean_ms, left(query,120)
     FROM pg_stat_statements ORDER BY mean_exec_time DESC LIMIT 10;"
   ```
2. Explain the query to see the plan:
   ```bash
   psql "$DATABASE_URL" -c "EXPLAIN (ANALYZE, BUFFERS) <query-with-real-parameters>;"
   ```
3. Check whether the table has useful indexes:
   ```bash
   psql "$DATABASE_URL" -c "SELECT indexname, indexdef FROM pg_indexes WHERE tablename = '<table>';"
   ```
4. Check how often the table is scanned sequentially versus by index:
   ```bash
   psql "$DATABASE_URL" -c "SELECT relname, seq_scan, idx_scan FROM pg_stat_user_tables WHERE relname = '<table>';"
   ```

## Remediation
- **Missing index on a filter or join column:** create it concurrently so writes are not blocked:
  ```bash
  psql "$DATABASE_URL" -c "CREATE INDEX CONCURRENTLY idx_<table>_<column> ON <table> (<column>);"
  ```
- **Filter on a computed expression:** create an expression index matching the query:
  ```bash
  psql "$DATABASE_URL" -c "CREATE INDEX CONCURRENTLY idx_<table>_lower_email ON <table> (lower(email));"
  ```
- **Query returns too many rows:** add `LIMIT` or pagination in the application.
- **Refresh statistics after a large load:**
  ```bash
  psql "$DATABASE_URL" -c "ANALYZE <table>;"
  ```

**Verify:**
```bash
psql "$DATABASE_URL" -c "EXPLAIN (ANALYZE, BUFFERS) <query>;"
```
The plan should show `Index Scan` or `Index Only Scan`, and the mean execution time should drop to baseline.

## Rollback
Drop the index if it adds write overhead without benefit:
```bash
psql "$DATABASE_URL" -c "DROP INDEX CONCURRENTLY IF EXISTS idx_<table>_<column>;"
```

## Escalation
- **Owner:** the owning application team, with the database team reviewing index changes
- **Page when:** a user-facing endpoint breaches its latency SLO for more than 15 minutes
- **Escalate to the database team when:** index creation affects write latency or disk space
