# Background Job Retry Storm

## Overview
A job keeps failing and retrying with too little delay, so the queue fills with retries and the job system and its dependencies are overloaded. Healthy jobs wait behind the failing ones.

**Severity:** SEV2 if other jobs or dependencies are affected, SEV3 otherwise
**Service:** Background job system (Celery, Sidekiq, Sidekiq-like queues, or a workflow engine)

## Symptoms
- Queue depth rising, with the same job type repeating
- Logs show the same exception with growing retry counts
- Dependency load increases in step with the retry count

## Prerequisites
- Access to the job system's dashboard and worker logs

## Diagnosis
1. Check queue depth and retry counts in the job system:
   ```bash
   kubectl -n <namespace> exec deploy/<worker> -- celery -A <app> inspect active | head -40
   ```
2. Group recent job failures by exception and job type:
   ```bash
   kubectl -n <namespace> logs deploy/<worker> --since=15m | grep -E 'Retrying|failed' | sed -E 's/[0-9a-f-]{8,}/<id>/g' | sort | uniq -c | sort -rn | head
   ```
3. Check whether the retry policy has a backoff and a maximum attempt count.
4. Check the dependency the job calls for errors at the same time.

## Remediation
- **Stop the storm:** pause the failing queue or job type while you fix it:
  ```bash
  kubectl -n <namespace> scale deployment/<worker> --replicas=0
  ```
  Only scale to zero if other queues are not on the same workers.
- **Add exponential backoff with jitter** and a maximum retry count in the job definition.
- **Move permanently failing jobs** to a dead-letter queue for review.
- **Fix the dependency** the job calls, then resume.
  ```bash
  kubectl -n <namespace> scale deployment/<worker> --replicas=4
  ```

**Verify:**
Queue depth should fall, and retries should space out over time instead of repeating immediately.

## Rollback
Restore the previous retry policy if the new backoff delays critical jobs too long. Scale workers back to their normal count.

## Escalation
- **Owner:** the team that owns the job
- **Page when:** the storm is overloading a shared dependency
- **Escalate to the owners of the dependency** if it is failing under the retry load
