# Kubernetes Pods Evicted Due to Disk Pressure

## Overview
A node is running low on disk space, so the kubelet sets the `DiskPressure` condition and evicts pods. Evicted pods show `Evicted` status until they are cleaned up.

**Severity:** SEV2 when many pods are evicted, SEV3 for a single node
**Service:** Cluster nodes (kubelet, container runtime, log and image storage)

## Symptoms
- `kubectl get pods` shows many pods with `STATUS: Evicted`
- Node condition `DiskPressure=True`
- Events show `The node was low on resource: ephemeral-storage`

## Prerequisites
- `kubectl` access to read nodes and pods
- SSH or SSM access to the affected node

## Diagnosis
1. Confirm the node condition and find the evicted pods:
   ```bash
   kubectl describe node <node-name> | grep -A2 DiskPressure
   kubectl get pods -A --field-selector=status.phase=Failed -o wide | grep Evicted | head -30
   ```
2. On the node, check which filesystem is full:
   ```bash
   df -h
   df -i
   ```
3. Find the largest directories under the container runtime and logs:
   ```bash
   sudo du -xh /var/lib/containerd /var/log 2>/dev/null | sort -rh | head -20
   ```
4. Check for pods writing large amounts of data to ephemeral storage:
   ```bash
   kubectl -n <namespace> get pod <pod-name> -o jsonpath='{.spec.containers[*].resources.limits.ephemeral-storage}{"\n"}'
   ```

## Remediation
- **Unused images filling disk:** prune them:
  ```bash
  sudo crictl rmi --prune
  ```
- **Large container logs:** rotate or truncate logs for the offending container, then check the log rotation settings on the node.
- **Evicted pods still listed:** delete them after the node recovers:
  ```bash
  kubectl get pods -A --field-selector=status.phase=Failed -o json | \
    kubectl delete -f - --ignore-not-found
  ```
- **Recurring problem:** set `ephemeral-storage` limits on the workload and expand the node's root volume.

**Verify:**
```bash
df -h /
kubectl describe node <node-name> | grep -A2 DiskPressure
```
`DiskPressure` should be `False`, and free space should be above the kubelet threshold (usually 15%).

## Rollback
Pruned images are re-pulled on demand, so pruning is safe to reverse. Do not delete log files that other tools still need for audit. Archive them first.

## Escalation
- **Owner:** platform team
- **Page when:** more than three nodes report DiskPressure, or a production workload has been evicted
- **Escalate to the owning team when:** a single workload is filling the disk
