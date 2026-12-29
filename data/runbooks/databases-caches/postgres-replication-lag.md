# PostgreSQL Replication Lag

## Overview
A streaming replica is falling behind the primary. Reads from the replica return stale data, and failover would lose recent writes.

**Severity:** SEV2 when lag exceeds the SLO, SEV1 if failover is needed
**Service:** PostgreSQL primary and replicas

## Symptoms
- Replica lag metric above threshold (for example 30 seconds)
- Stale data reported by users reading from replicas
- Monitoring shows `pg_stat_replication` with growing `replay_lag`

## Prerequisites
- `psql` access to the primary and replica with `pg_monitor` privileges
- Access to the host metrics for disk and network

## Diagnosis
1. Check replication status on the primary:
   ```bash
   psql "$PRIMARY_URL" -c "SELECT application_name, state, sent_lsn, replay_lsn,
     pg_size_pretty(pg_wal_lsn_diff(sent_lsn, replay_lsn)) AS replay_gap,
     write_lag, flush_lag, replay_lag FROM pg_stat_replication;"
   ```
2. Check the replica's replay delay:
   ```bash
   psql "$REPLICA_URL" -c "SELECT now() - pg_last_xact_replay_timestamp() AS replay_delay;"
   ```
3. Check whether the replica is blocked by long queries that conflict with replay:
   ```bash
   psql "$REPLICA_URL" -c "SELECT pid, now() - query_start AS runtime, left(query,100) FROM pg_stat_activity
     WHERE state = 'active' ORDER BY runtime DESC LIMIT 5;"
   ```
4. Check disk I/O and network on the replica host:
   ```bash
   iostat -x 1 5
   ```

## Remediation
- **Long-running read query blocking replay:** cancel it on the replica:
  ```bash
  psql "$REPLICA_URL" -c "SELECT pg_cancel_backend(<pid>);"
  ```
- **Replica I/O saturated:** move it to a larger instance or faster storage. Do this on a new replica first, then promote or replace.
- **Large bulk write on the primary:** pause the job or split it into smaller batches, and let the replica catch up.
- **Network throughput limit:** check the instance network allowance and move to a larger instance class if needed.

**Verify:**
```bash
psql "$REPLICA_URL" -c "SELECT now() - pg_last_xact_replay_timestamp() AS replay_delay;"
```
Replay delay should fall below 5 seconds.

## Rollback
Restore the previous replica configuration if a new instance class causes issues. Do not promote a lagging replica to primary without checking for data loss.

## Escalation
- **Owner:** database team
- **Page when:** lag exceeds 5 minutes, or the replica is marked as failed
- **Escalate to the incident commander before any failover**, because promotion of a lagging replica can lose writes
