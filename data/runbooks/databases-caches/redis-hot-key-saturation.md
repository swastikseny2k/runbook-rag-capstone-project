# Redis Hot Key Saturating a Shard

## Overview
One key receives a disproportionate share of requests, overloading the single Redis node that holds it. Latency rises for every client using that node, not just the hot key.

**Severity:** SEV2 if latency affects other services, SEV3 otherwise
**Service:** Redis cluster or sharded instances

## Symptoms
- One shard shows much higher CPU or network use than others
- Latency spikes for unrelated keys on the same shard
- A single key appears at the top of the command statistics

## Prerequisites
- `redis-cli` access to the cluster
- Access to per-shard metrics

## Diagnosis
1. Compare CPU and command rate per shard:
   ```bash
   for h in <shard-1> <shard-2> <shard-3>; do echo "== $h"; redis-cli -h $h INFO commandstats | sort -t= -k2 -nr | head -3; done
   ```
2. Find the hot key by sampling with the hotkeys option (requires LFU eviction):
   ```bash
   redis-cli -h <shard-host> --hotkeys
   ```
3. Check recent slow commands that touch the same key:
   ```bash
   redis-cli -h <shard-host> SLOWLOG GET 20
   ```
4. Check the key's type and size:
   ```bash
   redis-cli -h <shard-host> TYPE <hot-key>
   redis-cli -h <shard-host> MEMORY USAGE <hot-key>
   ```

## Remediation
- **Read-heavy hot key:** cache the value in the application for a short TTL (for example 1–5 seconds), which removes most of the load from Redis.
- **Write-heavy hot key:** shard the key by appending a suffix (for example a counter split across 10 keys), then sum on read.
- **Oversized value:** split large hashes or sets into smaller keys.
- **Short-term relief:** add read replicas and point read traffic at them.

**Verify:**
```bash
redis-cli -h <shard-host> INFO commandstats | sort -t= -k2 -nr | head -3
```
The hot key should no longer dominate the command statistics, and the shard CPU should return to the cluster average.

## Rollback
Remove the application-side cache if it causes stale data problems, and redeploy the previous version. Sharding changes require a data migration, so do not reverse them without a plan.

## Escalation
- **Owner:** the team that owns the service using the key
- **Page when:** the hot key causes latency breaches on other services
- **Escalate to the cache owner when:** the shard needs more capacity
