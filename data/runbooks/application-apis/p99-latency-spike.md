# p99 Latency Spike

## Overview
The 99th percentile response time has risen sharply, so a small share of requests are very slow. Averages may look fine, while users in the tail experience timeouts.

**Severity:** SEV2 if the latency SLO is breached for more than 10 minutes, SEV3 otherwise
**Service:** Any HTTP API

## Symptoms
- p99 latency on the dashboard is several times its baseline
- Timeouts in upstream clients or the gateway
- Average latency may remain normal

## Prerequisites
- Access to latency metrics, traces, and deployment history

## Diagnosis
1. Check whether the spike lines up with a deploy:
   ```bash
   kubectl -n <namespace> rollout history deployment/<service>
   ```
2. Find the slowest endpoints in the metrics system by p99, and see which route moved.
3. Pull slow traces from the tracing backend for the affected route, and check which span takes the most time.
4. Check database and cache latency, since they often cause tail latency:
   ```bash
   psql "$DATABASE_URL" -c "SELECT pid, now()-query_start AS runtime, left(query,80) FROM pg_stat_activity WHERE state='active' ORDER BY runtime DESC LIMIT 5;"
   ```
5. Check CPU throttling in the pods, which causes latency without errors:
   ```bash
   kubectl -n <namespace> top pods -l app=<service>
   ```

## Remediation
- **Regression from a deploy:** roll back:
  ```bash
  kubectl -n <namespace> rollout undo deployment/<service>
  ```
- **Slow query on a hot path:** add the missing index, or cache the result (see the PostgreSQL missing-index runbook).
- **CPU throttling:** raise the CPU limit or remove it, if the cluster policy allows.
- **Slow downstream service:** set a timeout and fallback on the call, and follow that service's runbook.

**Verify:**
Check the p99 dashboard for the route. It should return to within 20% of its baseline within 15 minutes.

## Rollback
Roll back the deploy or revert the configuration change if the fix made the latency worse. Remove any new cache TTL that causes stale data.

## Escalation
- **Owner:** the service's owning team
- **Page when:** the latency SLO is breached for more than 10 minutes
- **Escalate to the database or platform team** when the slow span is in a shared dependency
