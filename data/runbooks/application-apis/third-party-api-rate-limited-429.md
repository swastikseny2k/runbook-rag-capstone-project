# Third-Party API Rate Limiting (HTTP 429)

## Overview
Our service is making too many calls to a third-party API, which now responds with `429 Too Many Requests`. Features that depend on that API fail or degrade.

**Severity:** SEV2 if a core feature is affected, SEV3 otherwise
**Service:** Outbound calls to third-party APIs

## Symptoms
- Logs show `429 Too Many Requests` or `rate limit exceeded` from the provider
- Retries pile up and make the problem worse
- The provider's response includes a `Retry-After` header

## Prerequisites
- Access to the outbound client code and configuration
- Access to the provider dashboard showing current quota and usage

## Diagnosis
1. Count recent 429 responses by endpoint:
   ```bash
   kubectl -n <namespace> logs deploy/<service> --since=15m | grep -c '429'
   ```
2. Read the rate limit headers from a live call:
   ```bash
   curl -sI -H "Authorization: Bearer $PROVIDER_KEY" https://api.<provider>.com/v1/<endpoint> | grep -i ratelimit
   ```
3. Identify the caller causing the most traffic (a job, a loop, or a new feature).
4. Check whether retries are amplifying the load:
   ```bash
   kubectl -n <namespace> logs deploy/<service> --since=15m | grep -i 'retry' | wc -l
   ```

## Remediation
- **Retry storm:** stop immediate retries. Honor `Retry-After`, and use exponential backoff with jitter.
- **Batch job flooding the API:** pause it, or reduce its concurrency:
  ```bash
  kubectl -n <namespace> scale deployment/<batch-worker> --replicas=1
  ```
- **Quota too low for legitimate use:** request a higher limit from the provider, and add a client-side rate limiter in the meantime.
- **Cache responses** that do not change often, to reduce calls.

**Verify:**
```bash
kubectl -n <namespace> logs deploy/<service> --since=5m | grep -c '429'
```
The count should fall to zero, and the feature should complete its calls.

## Rollback
Restore the previous concurrency setting once the provider's quota is increased. Remove an added cache TTL if it serves stale data.

## Escalation
- **Owner:** the team that owns the integration
- **Page when:** a customer-facing feature is failing because of 429s
- **Escalate to the vendor manager** to request a quota increase
