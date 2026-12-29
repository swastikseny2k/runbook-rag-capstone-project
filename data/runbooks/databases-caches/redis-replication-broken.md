# Redis Replication Link Down

## Overview
A Redis replica has lost its link to the primary and stopped syncing. Reads from the replica return stale data, and failover could lose recent writes.

**Severity:** SEV2
**Service:** Redis primary and replicas

## Symptoms
- `INFO replication` on the replica shows `master_link_status:down`
- Logs show `MASTER <-> REPLICA sync: Connecting` or `Connection with master lost`
- Sentinel or the cluster manager reports the replica as unhealthy

## Prerequisites
- `redis-cli` access to the primary and replica
- Network access between the two hosts

## Diagnosis
1. Check the replica's view of the link:
   ```bash
   redis-cli -h <replica-host> INFO replication
   ```
2. Confirm the primary is healthy and accepting replicas:
   ```bash
   redis-cli -h <primary-host> INFO replication
   ```
3. Test network reachability on the replication port:
   ```bash
   nc -zv <primary-host> 6379
   ```
4. Check the replica's logs for the reason the sync failed:
   ```bash
   sudo journalctl -u redis --since "1 hour ago" | grep -Ei 'master|sync|timeout|auth' | tail -30
   ```
5. Check the primary's output buffer limits, which can disconnect slow replicas:
   ```bash
   redis-cli -h <primary-host> CONFIG GET client-output-buffer-limit
   ```

## Remediation
- **Authentication mismatch:** confirm the replica's `masterauth` matches the primary's `requirepass`, then restart the replica.
- **Network issue:** fix the security group or route, then the replica reconnects on its own.
- **Output buffer overflow during a full resync:** raise the replica output buffer limit, or reduce the write load during the resync.
- **Force a reconnect:**
  ```bash
  redis-cli -h <replica-host> REPLICAOF <primary-host> 6379
  ```

**Verify:**
```bash
redis-cli -h <replica-host> INFO replication | grep master_link_status
```
The value should be `master_link_status:up`, and `master_last_io_seconds_ago` should be low.

## Rollback
If you changed buffer limits, restore the previous values:
```bash
redis-cli -h <primary-host> CONFIG SET client-output-buffer-limit "replica 256mb 64mb 60"
```
If you pointed a replica at a different primary, reset it with `REPLICAOF NO ONE` only after the incident commander approves.

## Escalation
- **Owner:** the team that owns the cache
- **Page when:** the replica has been down for more than 10 minutes, and the primary is losing failover protection
- **Escalate to network when:** traffic between the primary and replica is blocked
