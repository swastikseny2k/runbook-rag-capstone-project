# Kubernetes Pod Killed by OOMKilled

## Overview
The container exceeded its memory limit and the kernel OOM killer terminated it. Kubernetes reports exit code 137 and reason `OOMKilled`.

**Severity:** SEV2 if it causes repeated restarts of a production service, SEV3 otherwise
**Service:** Any memory-limited workload

## Symptoms
- `kubectl describe pod` shows `Reason: OOMKilled` and `Exit Code: 137`
- Restart count climbs over time
- Memory graphs show a sawtooth pattern hitting the limit before each restart

## Prerequisites
- `kubectl` access to the namespace
- Access to metrics (Prometheus, or `metrics-server` with `kubectl top`)

## Diagnosis
1. Confirm the termination reason:
   ```bash
   kubectl -n <namespace> get pod <pod-name> -o jsonpath='{.status.containerStatuses[0].lastState.terminated}{"\n"}'
   ```
2. Compare the configured limit with current usage:
   ```bash
   kubectl -n <namespace> get pod <pod-name> -o jsonpath='{.spec.containers[0].resources}{"\n"}'
   kubectl -n <namespace> top pod <pod-name> --containers
   ```
3. Check the memory trend in Prometheus (adjust metric labels to your setup):
   ```bash
   curl -sG "$PROM_URL/api/v1/query_range" \
     --data-urlencode 'query=container_memory_working_set_bytes{namespace="<namespace>",pod=~"<app>.*"}' \
     --data-urlencode "start=$(date -d '-6 hours' +%s)" --data-urlencode "end=$(date +%s)" --data-urlencode 'step=300'
   ```
4. Check whether a recent deploy changed memory behavior:
   ```bash
   kubectl -n <namespace> rollout history deployment/<deployment-name>
   ```

## Remediation
- **Limit set too low for normal load:** raise the memory limit (and request) in the manifest, then apply:
  ```bash
  kubectl -n <namespace> set resources deployment/<deployment-name> --limits=memory=1Gi --requests=memory=768Mi
  ```
- **Memory leak after a recent release:** roll back to the previous revision while the leak is fixed:
  ```bash
  kubectl -n <namespace> rollout undo deployment/<deployment-name>
  ```
- **Runtime heap setting above the container limit** (for example a JVM `-Xmx` larger than the limit): lower the heap setting so it fits inside the limit.

**Verify:**
```bash
kubectl -n <namespace> rollout status deployment/<deployment-name>
kubectl -n <namespace> top pod -l app=<app-label> --containers
```
Memory stays below about 80% of the limit under normal load, and the restart count stops increasing.

## Rollback
Revert the resource change and roll back to the prior ReplicaSet:
```bash
kubectl -n <namespace> set resources deployment/<deployment-name> --limits=memory=<previous-limit>
kubectl -n <namespace> rollout undo deployment/<deployment-name>
```

## Escalation
- **Owner:** the workload's owning team
- **Page when:** restarts cause user-visible errors for more than 10 minutes
- **Escalate to the application owner when:** memory grows steadily without a plateau, which suggests a leak
