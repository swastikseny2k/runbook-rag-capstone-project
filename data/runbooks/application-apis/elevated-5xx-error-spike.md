# Elevated 5xx Error Rate Spike

## Overview
The rate of HTTP 5xx responses from a service has jumped above its normal baseline. Users see failed requests, and the cause is usually a recent release, a failing dependency, or resource exhaustion.

**Severity:** SEV1 if above 5% for more than 5 minutes, SEV2 if above 1%
**Service:** Any HTTP API

## Symptoms
- Error rate dashboard shows a sharp rise in 500, 502, 503, or 504 responses
- Customer reports of failed requests or timeouts
- Error logs show a common exception or upstream failure

## Prerequisites
- Access to the service's dashboards, logs, and deployment history
- `kubectl` or deploy access for rollbacks

## Diagnosis
1. Check whether a deploy happened near the start of the spike:
   ```bash
   kubectl -n <namespace> rollout history deployment/<service>
   ```
2. Group recent error logs by exception type:
   ```bash
   kubectl -n <namespace> logs deploy/<service> --since=15m | grep -E ' (ERROR|CRITICAL) ' | sed -E 's/[0-9a-f-]{8,}//g' | sort | uniq -c | sort -rn | head -15
   ```
3. Check the status code split by endpoint in the metrics system to find the affected route.
4. Check pod health and restarts:
   ```bash
   kubectl -n <namespace> get pods -l app=<service> -o wide
   ```
5. Check dependencies (database, cache, downstream APIs) for their own error spikes.

## Remediation
- **Spike started with a deploy:** roll back:
  ```bash
  kubectl -n <namespace> rollout undo deployment/<service>
  ```
- **Downstream dependency failing:** enable the circuit breaker or fallback, and follow that dependency's runbook.
- **Pods crashing or resource-starved:** scale out temporarily:
  ```bash
  kubectl -n <namespace> scale deployment/<service> --replicas=6
  ```
- **Bad input from one client causing exceptions:** block or rate limit that client at the gateway, after confirming with the owner.

**Verify:**
```bash
kubectl -n <namespace> rollout status deployment/<service>
```
The 5xx rate should return below 0.5% of requests within 10 minutes.

## Rollback
If a rollback made things worse, roll forward to the latest release with the fix:
```bash
kubectl -n <namespace> rollout undo deployment/<service> --to-revision=<revision>
```
Scale replicas back to the normal count once traffic is stable.

## Escalation
- **Owner:** the service's owning team
- **Page when:** the 5xx rate is above 1% for more than 5 minutes
- **Escalate to the incident commander** if the rate is above 5% or affects multiple services
