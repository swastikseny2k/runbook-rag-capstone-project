# Kubernetes Pod Stuck in Terminating

## Overview
A pod has been deleted but remains in `Terminating` for a long time. Usually the kubelet cannot stop its containers, or a finalizer is blocking deletion.

**Severity:** SEV3 for a single pod, SEV2 if it blocks a rollout or node drain
**Service:** Any workload

## Symptoms
- `kubectl get pods` shows `STATUS: Terminating` for more than a few minutes
- A rollout or node drain hangs waiting for the pod to exit
- Events show `Killing` with no subsequent termination, or the node is `NotReady`

## Prerequisites
- `kubectl` access to the namespace, including `delete` on pods
- Confirmation from the owning team before force deletion

## Diagnosis
1. Check how long the pod has been terminating and which finalizers are set:
   ```bash
   kubectl -n <namespace> get pod <pod-name> -o jsonpath='{.metadata.deletionTimestamp}{"\n"}{.metadata.finalizers}{"\n"}'
   ```
2. Check which node the pod is on, and whether that node is healthy:
   ```bash
   kubectl -n <namespace> get pod <pod-name> -o wide
   kubectl get node <node-name>
   ```
3. Check for a finalizer or volume detach issue:
   ```bash
   kubectl -n <namespace> get events --field-selector involvedObject.name=<pod-name> --sort-by=.lastTimestamp
   ```

## Remediation
- **Node is NotReady:** fix the node first (see "Node in NotReady State"). Pods clear once kubelet reconnects.
- **Stale finalizer from a controller that no longer runs:** remove the finalizer only after confirming nothing is still using the resource:
  ```bash
  kubectl -n <namespace> patch pod <pod-name> -p '{"metadata":{"finalizers":null}}'
  ```
- **Last resort, after owner approval:** force delete the pod. This skips graceful shutdown.
  ```bash
  kubectl -n <namespace> delete pod <pod-name> --grace-period=0 --force
  ```

**Verify:**
```bash
kubectl -n <namespace> get pod <pod-name>
```
The command should return `NotFound`, and the replacement pod should be `Running`.

## Rollback
A force-deleted pod cannot be restored. If data was in flight, check the application's recovery path and replay or reconcile as needed. Restore a removed finalizer only if the controller that owns it is back and expects it.

## Escalation
- **Owner:** the workload's owning team, to confirm that force deletion is safe
- **Page when:** a production rollout or node drain is blocked for more than 15 minutes
- **Escalate to platform when:** finalizers from a cluster-wide controller are blocking deletion across many resources
