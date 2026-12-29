# Python Worker Memory Leak

## Overview
A Python worker's memory grows steadily without releasing, until it is killed or restarted. The leak is often caused by unbounded caches, objects kept in global lists, or reference cycles held by a library.

**Severity:** SEV3, SEV2 if restarts cause job failures
**Service:** Python background workers (Celery, RQ, or custom)

## Symptoms
- Memory graph shows a steady upward slope with no plateau
- Workers are OOMKilled or restarted every few hours
- Job failures spike just before each restart

## Prerequisites
- `kubectl` access to the worker namespace
- Access to memory metrics
- Permission to run a debug build or profiling in staging

## Diagnosis
1. Confirm the trend and restart frequency:
   ```bash
   kubectl -n <namespace> get pods -l app=<worker> -o custom-columns=NAME:.metadata.name,RESTARTS:.status.containerStatuses[0].restartCount
   kubectl -n <namespace> top pods -l app=<worker> --containers
   ```
2. Check whether the growth started with a specific release:
   ```bash
   kubectl -n <namespace> rollout history deployment/<worker>
   ```
3. Take a heap snapshot in a staging replica with `tracemalloc` enabled by an environment variable. Compare two snapshots taken at different times:
   ```bash
   kubectl -n <staging-namespace> exec deploy/<worker> -- python -c "import tracemalloc; print(tracemalloc.is_tracing())"
   ```
4. Check for unbounded in-process caches or a global list that grows with each job. Search the code for module-level dictionaries and lists.

## Remediation
- **Short-term:** restart the workers on a schedule to bound memory, and set a memory limit so the restart is orderly:
  ```bash
  kubectl -n <namespace> rollout restart deployment/<worker>
  ```
- **Unbounded cache:** replace it with an LRU cache with a maximum size, or move it to Redis with a TTL.
- **Accumulating objects in a global list:** clear them after each job, or stop keeping them.
- **Library holding references:** upgrade the library, or recycle worker processes after a set number of jobs (for example `max-tasks-per-child` in Celery).

**Verify:**
```bash
kubectl -n <namespace> top pods -l app=<worker> --containers
```
Memory should plateau over a 24-hour window instead of rising steadily.

## Rollback
Restore the previous release if the fix introduced job failures. Remove the scheduled restarts once the leak is fixed.

## Escalation
- **Owner:** the team that owns the worker
- **Page when:** restarts cause job failures for a customer-facing workflow
- **Escalate to the platform team** if the worker's memory limit must change
