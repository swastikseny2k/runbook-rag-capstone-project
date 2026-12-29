# Kubernetes Pod Readiness Probe Failing

## Overview
A pod is running, but its readiness probe fails, so it is removed from Service endpoints. Traffic drops even though the process is alive.

**Severity:** SEV2 if it reduces production capacity, SEV3 otherwise
**Service:** Any workload with a readiness probe

## Symptoms
- `kubectl get pods` shows `Running` with `READY 0/1`
- Events show `Readiness probe failed: HTTP probe failed with statuscode: 503` or `connection refused`
- Service has fewer endpoints than expected

## Prerequisites
- `kubectl` access to the namespace
- Ability to run `kubectl exec` into the pod

## Diagnosis
1. Check probe configuration and failure events:
   ```bash
   kubectl -n <namespace> describe pod <pod-name> | grep -E 'Readiness|Liveness|probe failed'
   ```
2. Test the probe endpoint from inside the pod:
   ```bash
   kubectl -n <namespace> exec <pod-name> -- curl -s -o /dev/null -w '%{http_code}\n' localhost:<port>/readyz
   ```
3. Check the application logs around the failure:
   ```bash
   kubectl -n <namespace> logs <pod-name> --tail=200
   ```
4. Check dependencies the readiness check relies on (database, cache, downstream API) from inside the pod:
   ```bash
   kubectl -n <namespace> exec <pod-name> -- nc -zv <db-host> 5432
   ```

## Remediation
- **Dependency down:** fix the dependency first (see the database or cache runbooks). Pods become Ready automatically.
- **Probe too strict for slow startup:** add a `startupProbe`, or raise `initialDelaySeconds` and `timeoutSeconds`, then apply the manifest.
- **Probe checks too much:** the readiness probe should check only whether the pod can serve traffic. Move dependency checks to a separate health endpoint if needed.
- **Application bug:** roll back to the last working image:
  ```bash
  kubectl -n <namespace> rollout undo deployment/<deployment-name>
  ```

**Verify:**
```bash
kubectl -n <namespace> get pods -l app=<app-label>
kubectl -n <namespace> get endpoints <service-name>
```
Pods should show `READY 1/1`, and the endpoint list should match the number of running pods.

## Rollback
Restore the previous probe settings from version control and redeploy. Do not remove the readiness probe to hide the problem, since that sends traffic to pods that are not ready.

## Escalation
- **Owner:** the workload's owning team
- **Page when:** fewer than half of the service's pods are Ready for more than 5 minutes
- **Escalate to the dependency owner when:** the probe fails because a shared dependency is down
