# PostgreSQL Primary Unavailable: Replica Promotion

## Overview
The primary database is unreachable or failing, and a standby replica must be promoted to become the new primary. Promotion is a one-way change and can lose writes that were not replicated.

**Severity:** SEV1
**Service:** PostgreSQL primary and standby replicas

## Symptoms
- Connections to the primary time out or are refused
- Health checks for the primary fail for more than 2 minutes
- Application errors show `cannot execute INSERT in a read-only transaction` or connection failures

## Prerequisites
- Incident commander approval for promotion
- Access to the standby and the application configuration (DNS or connection string)
- Current replication lag measured before promotion

## Diagnosis
1. Confirm the primary is actually unavailable, not just slow:
   ```bash
   pg_isready -h <primary-host> -p 5432
   ```
2. Check the standby's replay position and lag:
   ```bash
   psql "$STANDBY_URL" -c "SELECT pg_last_wal_replay_lsn(), now() - pg_last_xact_replay_timestamp() AS lag;"
   ```
3. Confirm the standby is in recovery:
   ```bash
   psql "$STANDBY_URL" -c "SELECT pg_is_in_recovery();"
   ```
4. Record the lag and LSN in the incident channel before promoting.

## Remediation
- **Promote the standby** after approval:
  ```bash
  psql "$STANDBY_URL" -c "SELECT pg_promote();"
  ```
  Or, on a host-based setup:
  ```bash
  pg_ctl promote -D /var/lib/postgresql/data
  ```
- **Point the application at the new primary:** update the DNS record or connection string, then restart the application pools.
- **Rebuild the old primary as a standby** once it is recovered. Do not let it rejoin as a primary, because that causes a split brain.

**Verify:**
```bash
psql "$NEW_PRIMARY_URL" -c "SELECT pg_is_in_recovery();"
```
The result should be `f`, and application writes should succeed.

## Rollback
Promotion cannot be undone. If the old primary recovers, it must be rebuilt from the new primary before rejoining the cluster.

## Escalation
- **Owner:** database team, with the incident commander making the final call
- **Page when:** the primary is unreachable for more than 2 minutes
- **Escalate to the application owners** so they can check for missing writes after promotion
