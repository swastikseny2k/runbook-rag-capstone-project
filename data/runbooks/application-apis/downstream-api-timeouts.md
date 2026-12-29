# Downstream API Timeouts

## Overview
Our service calls another internal API, and those calls time out. The timeouts hold request threads open, which can exhaust our own worker pool and cause errors across unrelated endpoints.

**Severity:** SEV2, SEV1 if it cascades to other services
**Service:** Service-to-service HTTP calls

## Symptoms
- Logs show `ReadTimeout`, `ConnectTimeout`, or `context deadline exceeded` for one dependency
- Our latency rises, and our worker threads are all busy
- The dependency's own dashboard shows high latency or errors

## Prerequisites
- Access to our logs and metrics, and the dependency's dashboards
- Knowledge of the dependency's owner

## Diagnosis
1. Count timeouts by dependency:
   ```bash
   kubectl -n <namespace> logs deploy/<service> --since=15m | grep -Ei 'timeout|deadline exceeded' | grep -o '<dependency-host>' | sort | uniq -c
   ```
2. Test the dependency from inside our pod:
   ```bash
   kubectl -n <namespace> exec deploy/<service> -- curl -s -o /dev/null -w '%{http_code} %{time_total}s\n' http://<dependency-host>/healthz
   ```
3. Check our client timeout and retry settings in configuration.
4. Check the dependency's pods and recent deploys:
   ```bash
   kubectl -n <dependency-namespace> get pods -l app=<dependency>
   kubectl -n <dependency-namespace> rollout history deployment/<dependency>
   ```

## Remediation
- **Dependency overloaded:** reduce our call rate, such as by pausing batch jobs, or ask the owner to scale.
- **Our retries amplifying the load:** lower the retry count and add jitter. Retries should not exceed one or two attempts for non-idempotent calls.
- **No circuit breaker:** enable one, so calls fail fast and serve a fallback when the dependency is unhealthy.
- **Timeout too long for the caller's budget:** set a deadline that fits inside our own request timeout.

**Verify:**
```bash
kubectl -n <namespace> logs deploy/<service> --since=5m | grep -ci 'deadline exceeded'
```
The count should fall, and our latency should return to baseline.

## Rollback
Restore the previous timeout and retry configuration if the new settings cause failures that were previously masked. Remove a fallback once the dependency is stable.

## Escalation
- **Owner:** the service's owning team
- **Page when:** our service is failing because of a dependency for more than 10 minutes
- **Escalate to the dependency's owning team** with the evidence from our logs
