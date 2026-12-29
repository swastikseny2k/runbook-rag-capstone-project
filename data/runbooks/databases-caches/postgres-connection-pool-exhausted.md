# PostgreSQL Connection Pool Exhausted

## Overview
The application cannot get a database connection because the pool is full, or PostgreSQL has reached `max_connections`. Requests queue and then fail.

**Severity:** SEV1 for production outages, SEV2 for degraded performance
**Service:** PostgreSQL and the connection pooler (PgBouncer or the application pool)

## Symptoms
- Application logs show `FATAL: sorry, too many clients already` or `remaining connection slots are reserved`
- Or `timeout acquiring connection from pool`
- `pg_stat_activity` count is near `max_connections`

## Prerequisites
- `psql` access with `pg_monitor` privileges
- Access to the PgBouncer admin console (`psql -p 6432 pgbouncer`) if used

## Diagnosis
1. Count connections by state and application:
   ```bash
   psql "$DATABASE_URL" -c "SELECT application_name, state, count(*) FROM pg_stat_activity
     GROUP BY application_name, state ORDER BY count(*) DESC;"
   ```
2. Compare with the configured limit:
   ```bash
   psql "$DATABASE_URL" -c "SHOW max_connections;"
   ```
3. Check PgBouncer pool usage if it is in front of the database:
   ```bash
   psql -h <pgbouncer-host> -p 6432 -U <admin-user> pgbouncer -c "SHOW POOLS;"
   ```
4. Look for connections held open inside transactions, which block the pool:
   ```bash
   psql "$DATABASE_URL" -c "SELECT pid, now() - xact_start AS xact_age, left(query,100) FROM pg_stat_activity
     WHERE state LIKE 'idle in transaction%' ORDER BY xact_age DESC LIMIT 10;"
   ```

## Remediation
- **Idle-in-transaction sessions:** terminate the oldest ones, then fix the code path that leaves transactions open:
  ```bash
  psql "$DATABASE_URL" -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity
    WHERE state LIKE 'idle in transaction%' AND now() - xact_start > interval '5 minutes';"
  ```
- **Application pool too large for the server:** reduce the pool size per instance, or route through PgBouncer.
- **Traffic spike:** scale PgBouncer or the application, while keeping total connections below `max_connections`.
- **Set a server-side timeout to protect the pool:**
  ```bash
  psql "$DATABASE_URL" -c "ALTER ROLE <app-role> SET idle_in_transaction_session_timeout = '60s';"
  ```

**Verify:**
```bash
psql "$DATABASE_URL" -c "SELECT count(*) FROM pg_stat_activity;"
```
The count should stay below 80% of `max_connections`, and the application should stop logging pool timeouts.

## Rollback
Remove the timeout if it breaks legitimate long transactions:
```bash
psql "$DATABASE_URL" -c "ALTER ROLE <app-role> RESET idle_in_transaction_session_timeout;"
```
Restore the previous pool size from version control.

## Escalation
- **Owner:** database team, with the application team for pool configuration
- **Page when:** requests are failing with connection errors for more than 5 minutes
- **Escalate to the incident commander when:** the database is refusing connections entirely
