# Kubernetes Pod Stuck in CrashLoopBackOff

## Overview
A container starts, exits with an error, and Kubernetes restarts it with increasing back-off delay. The pod shows `CrashLoopBackOff` and never becomes Ready.

**Severity:** SEV2 if user-facing traffic is affected, SEV3 otherwise
**Service:** Any workload running on the cluster

## Symptoms
- `kubectl get pods` shows `STATUS: CrashLoopBackOff` and a rising `RESTARTS` count
- Events show `Back-off restarting failed container`
- Service returns 503s or fewer replicas than desired are Ready

## Prerequisites
- `kubectl` access to the target namespace with `get`, `describe`, and `logs` permissions
- Read access to the deployment's manifest or Helm values

## Diagnosis
1. Identify the failing pods and their restart counts:
   ```bash
   kubectl -n <namespace> get pods -l app=<app-label> -o wide
   ```
2. Check the last exit code and reason:
   ```bash
   kubectl -n <namespace> describe pod <pod-name> | sed -n '/Last State/,/Ready/p'
   ```
3. Read logs from the previous (crashed) container:
   ```bash
   kubectl -n <namespace> logs <pod-name> --previous --tail=200
   ```
4. Confirm the image and command the pod is actually running:
   ```bash
   kubectl -n <namespace> get pod <pod-name> -o jsonpath='{.spec.containers[*].image}{"\n"}{.spec.containers[*].command}{"\n"}'
   ```
5. Check for missing config or secrets referenced by the pod:
   ```bash
   kubectl -n <namespace> get events --field-selector involvedObject.name=<pod-name> --sort-by=.lastTimestamp
   ```

## Remediation
- **Application error from a bad config value:** correct the ConfigMap or Helm value, then roll the deployment:
  ```bash
  kubectl -n <namespace> rollout restart deployment/<deployment-name>
  ```
- **Bad image tag:** roll back to the last known good revision:
  ```bash
  kubectl -n <namespace> rollout undo deployment/<deployment-name>
  ```
- **Liveness probe too aggressive** (exit code 137, probe failure events): increase `initialDelaySeconds` or `failureThreshold` in the manifest and apply it.

**Verify:**
```bash
kubectl -n <namespace> rollout status deployment/<deployment-name> --timeout=5m
kubectl -n <namespace> get pods -l app=<app-label>
```
All pods should show `Running` with `READY 1/1` and the restart count stops increasing.

## Rollback
If the fix makes things worse, undo the rollout:
```bash
kubectl -n <namespace> rollout undo deployment/<deployment-name>
kubectl -n <namespace> rollout status deployment/<deployment-name>
```

## Escalation
- **Owner:** the team that owns the workload (see the service catalog)
- **Page the owner when:** the crash loop persists for more than 15 minutes, or more than 25% of replicas are down
- **Escalate to platform on-call when:** the crash happens across multiple unrelated workloads at the same time
