# PostgreSQL Deadlock Spike

## Overview
Transactions are deadlocking more often than normal. PostgreSQL aborts one transaction in each deadlock, so requests fail intermittently.

**Severity:** SEV2 if errors affect users, SEV3 for batch jobs
**Service:** PostgreSQL primary and the applications writing to it

## Symptoms
- Logs show `ERROR: deadlock detected` with `DETAIL: Process X waits for ShareLock on transaction Y`
- Rising error rate on write endpoints or batch jobs
- `pg_stat_database.deadlocks` increasing

## Prerequisites
- `psql` access with `pg_monitor` privileges
- Access to the PostgreSQL server log

## Diagnosis
1. Check the deadlock counter over time:
   ```bash
   psql "$DATABASE_URL" -c "SELECT datname, deadlocks FROM pg_stat_database WHERE datname = current_database();"
   ```
2. Find the deadlock details in the server log:
   ```bash
   grep -A10 'deadlock detected' /var/log/postgresql/postgresql-*.log | tail -60
   ```
3. Identify the tables and statements involved in the log's `DETAIL` and `STATEMENT` lines.
4. Look for transactions currently waiting on locks:
   ```bash
   psql "$DATABASE_URL" -c "SELECT locktype, relation::regclass, mode, granted, pid, left(query,80)
     FROM pg_locks l JOIN pg_stat_activity a USING (pid) WHERE NOT granted;"
   ```

## Remediation
- **Inconsistent lock order in application code:** change the code so every transaction updates rows in the same order (for example by sorted primary key). Deploy the fix.
- **Long transactions holding locks:** shorten them by committing in smaller batches.
- **Hot row contention:** use `SELECT ... FOR UPDATE SKIP LOCKED` for queue-like workloads, or add application-level retries with jitter.
- **Immediate mitigation:** retry deadlocked transactions in the application, with a small backoff. Do not disable deadlock detection.

**Verify:**
```bash
psql "$DATABASE_URL" -c "SELECT deadlocks FROM pg_stat_database WHERE datname = current_database();"
```
Run the check again after 15 minutes. The counter should stop increasing at the previous rate.

## Rollback
If the lock-order change causes new errors, redeploy the previous application version. Keep the retry logic in place, since it is safe with either version.

## Escalation
- **Owner:** the application team that owns the failing transactions
- **Page when:** deadlocks cause user-facing failures above 1% of writes
- **Escalate to the database team when:** the deadlocks involve schema changes or migrations
