# PostgreSQL Table Bloat and Autovacuum Lag

## Overview
Dead rows are accumulating because autovacuum is not keeping up. Tables and indexes grow, queries slow down, and disk usage rises.

**Severity:** SEV3 normally, SEV2 if disk or query latency is affected
**Service:** PostgreSQL storage and maintenance

## Symptoms
- Table size growing with no matching data growth
- Sequential scans slowing down on busy tables
- `n_dead_tup` in `pg_stat_user_tables` high and not dropping
- Autovacuum workers busy for long periods

## Prerequisites
- `psql` access with `pg_monitor` privileges
- Maintenance window approval for `VACUUM FULL`, which locks the table

## Diagnosis
1. Find tables with the most dead rows and their last autovacuum time:
   ```bash
   psql "$DATABASE_URL" -c "SELECT relname, n_live_tup, n_dead_tup, last_autovacuum, last_autoanalyze
     FROM pg_stat_user_tables ORDER BY n_dead_tup DESC LIMIT 15;"
   ```
2. Check current autovacuum activity:
   ```bash
   psql "$DATABASE_URL" -c "SELECT pid, now()-xact_start AS age, left(query,100) FROM pg_stat_activity WHERE query LIKE 'autovacuum%';"
   ```
3. Check table and index sizes:
   ```bash
   psql "$DATABASE_URL" -c "SELECT relname, pg_size_pretty(pg_total_relation_size(relid)) FROM pg_stat_user_tables ORDER BY pg_total_relation_size(relid) DESC LIMIT 10;"
   ```
4. Check whether a long transaction is preventing cleanup:
   ```bash
   psql "$DATABASE_URL" -c "SELECT pid, now()-xact_start AS xact_age, state, left(query,80) FROM pg_stat_activity
     WHERE xact_start IS NOT NULL ORDER BY xact_age DESC LIMIT 5;"
   ```

## Remediation
- **Long transaction blocking vacuum:** end it with approval, or fix the application.
- **Autovacuum too slow for a hot table:** tune the table's settings:
  ```bash
  psql "$DATABASE_URL" -c "ALTER TABLE <table> SET (autovacuum_vacuum_scale_factor = 0.02, autovacuum_vacuum_cost_limit = 1000);"
  ```
- **Immediate cleanup without locking writes:**
  ```bash
  psql "$DATABASE_URL" -c "VACUUM (VERBOSE, ANALYZE) <table>;"
  ```
- **Severe bloat needing space back:** `VACUUM FULL` rewrites the table and takes an exclusive lock. Schedule it in a maintenance window, or use an online repack tool.

**Verify:**
```bash
psql "$DATABASE_URL" -c "SELECT relname, n_dead_tup, last_autovacuum FROM pg_stat_user_tables WHERE relname = '<table>';"
```
`n_dead_tup` should be near zero, and `last_autovacuum` should be recent.

## Rollback
Autovacuum tuning can be reverted with `RESET`:
```bash
psql "$DATABASE_URL" -c "ALTER TABLE <table> RESET (autovacuum_vacuum_scale_factor, autovacuum_vacuum_cost_limit);"
```
`VACUUM FULL` cannot be undone. Take a backup before running it on large tables.

## Escalation
- **Owner:** database team
- **Page when:** disk usage exceeds 85% because of bloat, or vacuum has not run on a critical table for more than 24 hours
- **Escalate to the owning team when:** the bloat comes from a specific application pattern
