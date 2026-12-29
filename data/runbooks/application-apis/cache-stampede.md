# Cache Stampede After Expiry

## Overview
A popular cache key expired, and many requests missed the cache at once. All of them query the database or regenerate the value, which overloads the backend and slows the whole service.

**Severity:** SEV2 if the backend is saturated, SEV3 otherwise
**Service:** Application caching layer (Redis or in-process cache) in front of a database or API

## Symptoms
- Sudden spike in database or backend requests that matches a cache TTL boundary
- Cache hit rate drops sharply for one key or key group
- Latency and error rates rise together for a short period, then recover

## Prerequisites
- Access to the cache and application metrics
- `redis-cli` access if Redis is used

## Diagnosis
1. Check the cache hit rate over time:
   ```bash
   redis-cli -h <cache-host> INFO stats | grep -E 'keyspace_hits|keyspace_misses'
   ```
2. Identify the key that expired, using the application's cache metrics or logs for the hot key name.
3. Check the TTL values set by the application for that key:
   ```bash
   redis-cli -h <cache-host> TTL <hot-key>
   ```
4. Check for many simultaneous regenerations in logs:
   ```bash
   kubectl -n <namespace> logs deploy/<service> --since=15m | grep -i 'cache miss' | cut -c1-120 | sort | uniq -c | sort -rn | head
   ```

## Remediation
- **Immediate relief:** serve the stale value while one request refreshes it, if the application supports it.
- **Lock or single-flight the regeneration:** allow only one request to rebuild the value at a time. Other requests wait briefly or get the stale copy.
- **Spread expirations:** add random jitter to TTLs, so keys do not expire together.
- **Pre-warm the hot key** before its TTL expires, with a background refresh job.

**Verify:**
```bash
redis-cli -h <cache-host> INFO stats | grep keyspace_hits
```
Backend request rate should stay flat through the next expiry boundary.

## Rollback
Remove the single-flight lock if it causes requests to hang. Restore the previous TTL configuration if jitter causes stale data problems.

## Escalation
- **Owner:** the owning application team
- **Page when:** the backend is saturated because of cache misses for more than 10 minutes
- **Escalate to the database team** if the backend is a shared primary
