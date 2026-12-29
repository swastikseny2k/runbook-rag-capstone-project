# MySQL Replica Lag

## Overview
A MySQL replica is applying changes more slowly than the primary produces them. Replica reads are stale, and the gap grows while writes continue.

**Severity:** SEV2 when lag exceeds the SLO
**Service:** MySQL primary and replicas

## Symptoms
- `Seconds_Behind_Source` (or `Seconds_Behind_Master` on older versions) increasing
- Users report stale data from replica-backed reads
- Replica I/O or SQL thread shows high load

## Prerequisites
- `mysql` client access with `REPLICATION CLIENT` privileges on the replica
- Access to host metrics for the replica

## Diagnosis
1. Check replica status:
   ```bash
   mysql -h <replica-host> -u <user> -p -e "SHOW REPLICA STATUS\G" | grep -E 'Seconds_Behind|Replica_IO_Running|Replica_SQL_Running|Last_SQL_Error'
   ```
2. Check for lock waits or long queries on the replica:
   ```bash
   mysql -h <replica-host> -u <user> -p -e "SELECT id, time, state, LEFT(info,100) FROM information_schema.processlist WHERE command <> 'Sleep' ORDER BY time DESC LIMIT 10;"
   ```
3. Check whether the replica is single-threaded for applying changes:
   ```bash
   mysql -h <replica-host> -u <user> -p -e "SHOW VARIABLES LIKE 'replica_parallel_workers';"
   ```
4. Check disk I/O on the replica host:
   ```bash
   iostat -x 1 5
   ```

## Remediation
- **Single-threaded apply:** enable parallel replication with logical clock mode:
  ```bash
  mysql -h <replica-host> -u <user> -p -e "STOP REPLICA SQL_THREAD; SET GLOBAL replica_parallel_workers = 8; SET GLOBAL replica_parallel_type = 'LOGICAL_CLOCK'; START REPLICA SQL_THREAD;"
  ```
- **Replica I/O saturated:** move the replica to faster storage or a larger instance.
- **Large batch job on the primary:** split the job into smaller transactions.
- **Long query on the replica blocking apply:** kill it, after checking it is not needed:
  ```bash
  mysql -h <replica-host> -u <user> -p -e "KILL QUERY <id>;"
  ```

**Verify:**
```bash
mysql -h <replica-host> -u <user> -p -e "SHOW REPLICA STATUS\G" | grep Seconds_Behind
```
The value should be below 5 seconds.

## Rollback
If you changed parallel workers and replication errors appear, reduce the workers back to the previous value and restart the SQL thread:
```bash
mysql -h <replica-host> -u <user> -p -e "STOP REPLICA SQL_THREAD; SET GLOBAL replica_parallel_workers = 1; START REPLICA SQL_THREAD;"
```

## Escalation
- **Owner:** database team
- **Page when:** lag exceeds 5 minutes on a production replica
- **Escalate to the incident commander before any failover**, because a lagging replica can lose writes if promoted
