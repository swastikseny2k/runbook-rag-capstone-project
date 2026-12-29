# Redis Latency Spikes

## Overview
Redis responds slowly for a subset of commands, or intermittently for all clients. Causes include slow commands, forking for persistence, and swapping.

**Severity:** SEV2 when the cache is on a critical path, SEV3 otherwise
**Service:** Redis instance

## Symptoms
- Client timeouts that come and go
- `redis-cli --latency` shows spikes above 50 ms
- `SLOWLOG` shows entries with long execution times

## Prerequisites
- `redis-cli` access to the instance
- Shell access to the host for system checks

## Diagnosis
1. Check the slow log:
   ```bash
   redis-cli -h <host> SLOWLOG GET 20
   redis-cli -h <host> CONFIG GET slowlog-log-slower-than
   ```
2. Measure latency over time:
   ```bash
   redis-cli -h <host> --latency-history -i 5
   ```
3. Check whether a background save (fork) is causing pauses:
   ```bash
   redis-cli -h <host> INFO persistence | grep -E 'rdb_bgsave_in_progress|aof_rewrite_in_progress|latest_fork_usec'
   ```
4. Check for swapping on the host:
   ```bash
   free -m
   vmstat 1 5
   ```

## Remediation
- **Slow commands in the slow log:** stop the caller, or replace the command (for example `KEYS` with `SCAN`, or a large `HGETALL` with `HSCAN`).
- **Fork pauses during persistence:** move snapshots to a replica, or reduce the save frequency.
- **Host swapping:** move to an instance with enough memory, or lower `maxmemory`.
- **Transparent huge pages enabled:** disable them on the host, since they cause latency spikes in Redis.
  ```bash
  echo never | sudo tee /sys/kernel/mm/transparent_hugepage/enabled
  ```

**Verify:**
```bash
redis-cli -h <host> --latency -i 1
```
Latency should stay below 5 ms, and the slow log should stop adding entries.

## Rollback
Re-enable transparent huge pages only if they are required by another workload:
```bash
echo always | sudo tee /sys/kernel/mm/transparent_hugepage/enabled
```

## Escalation
- **Owner:** the team that owns the cache
- **Page when:** user-facing timeouts persist for more than 10 minutes
- **Escalate to the platform team when:** the host is swapping or the hypervisor shows CPU steal
