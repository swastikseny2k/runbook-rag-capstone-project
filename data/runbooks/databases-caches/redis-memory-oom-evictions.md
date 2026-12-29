# Redis Out of Memory and Key Evictions

## Overview
Redis has reached its `maxmemory` limit and is evicting keys to make room, or refusing writes with an OOM error. Cache hit rates drop and backing databases take more load.

**Severity:** SEV2 if the cache backs a critical path, SEV3 otherwise
**Service:** Redis cache or data store

## Symptoms
- Client errors: `OOM command not allowed when used memory > 'maxmemory'`
- `evicted_keys` in `INFO stats` increasing quickly
- Cache hit ratio falling and database load rising

## Prerequisites
- `redis-cli` access to the instance (with AUTH if enabled)
- Read access to the cache's metrics dashboard

## Diagnosis
1. Check memory use, limit, and eviction policy:
   ```bash
   redis-cli -h <host> -p 6379 INFO memory | grep -E 'used_memory_human|maxmemory_human|maxmemory_policy|mem_fragmentation_ratio'
   ```
2. Check eviction and hit rate:
   ```bash
   redis-cli -h <host> INFO stats | grep -E 'evicted_keys|keyspace_hits|keyspace_misses'
   ```
3. Find the largest key groups by sampling the keyspace:
   ```bash
   redis-cli -h <host> --bigkeys --i 0.1
   ```
4. Check key count and TTL coverage:
   ```bash
   redis-cli -h <host> INFO keyspace
   ```

## Remediation
- **Keys without TTLs filling memory:** find the namespace responsible and add TTLs in the application. Do not run `KEYS *` on a production instance.
- **Memory limit too small:** raise `maxmemory` or move to a larger instance class (for managed Redis, use the provider's resize operation).
- **Hot key or oversized values:** split large values, or move them to a different store.
- **Emergency eviction is acceptable for a pure cache:** confirm the policy is `allkeys-lru` or `volatile-lru`, not `noeviction`, for cache workloads:
  ```bash
  redis-cli -h <host> CONFIG GET maxmemory-policy
  redis-cli -h <host> CONFIG SET maxmemory-policy allkeys-lru
  ```

**Verify:**
```bash
redis-cli -h <host> INFO memory | grep used_memory_human
redis-cli -h <host> INFO stats | grep evicted_keys
```
Memory should stay below 80% of `maxmemory`, and evictions should stop climbing.

## Rollback
Restore the previous policy if the eviction setting caused data loss in a store that is not a cache:
```bash
redis-cli -h <host> CONFIG SET maxmemory-policy noeviction
```

## Escalation
- **Owner:** the team that owns the cache, with the owning application team for key design
- **Page when:** writes are refused in production, or the hit rate drops below 50% for more than 10 minutes
- **Escalate to the database team when:** the load shifts to a primary database
