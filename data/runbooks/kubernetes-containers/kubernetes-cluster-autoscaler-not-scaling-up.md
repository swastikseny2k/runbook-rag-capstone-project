# Kubernetes Cluster Autoscaler Not Scaling Up

## Overview
Pods are Pending because of insufficient capacity, but the cluster autoscaler does not add nodes. The node group may be at max size, backed off, or failing to launch instances.

**Severity:** SEV2 when production pods cannot schedule, SEV3 otherwise
**Service:** Cluster autoscaler and node groups

## Symptoms
- Pods stay `Pending` with `Insufficient cpu` events, but node count does not change
- Autoscaler logs show `scale-up: setting group size` followed by no node joining, or `backoff`
- Cloud console shows failed instance launches

## Prerequisites
- `kubectl` access to `kube-system`
- Cloud access to view autoscaling groups and their activity history

## Diagnosis
1. Check the autoscaler status ConfigMap, which summarizes each node group:
   ```bash
   kubectl -n kube-system get configmap cluster-autoscaler-status -o yaml | sed -n '/data:/,/^  [a-z]/p' | head -60
   ```
2. Look for scale-up errors in the autoscaler logs:
   ```bash
   kubectl -n kube-system logs deploy/cluster-autoscaler --tail=300 | grep -Ei 'scale-up|backoff|failed|max'
   ```
3. Check the node group's max size and current count:
   ```bash
   aws autoscaling describe-auto-scaling-groups --auto-scaling-group-names <asg-name> \
     --query 'AutoScalingGroups[0].{Min:MinSize,Max:MaxSize,Desired:DesiredCapacity,Current:Instances[].InstanceId}'
   ```
4. Check the ASG activity for launch failures:
   ```bash
   aws autoscaling describe-scaling-activities --auto-scaling-group-name <asg-name> --max-items 10 \
     --query 'Activities[].{Status:StatusCode,Cause:StatusMessage}'
   ```

## Remediation
- **At max size:** raise the max size for the group:
  ```bash
  aws autoscaling update-auto-scaling-group --auto-scaling-group-name <asg-name> --max-size 30
  ```
- **Launch failures (InsufficientInstanceCapacity, VcpuLimitExceeded):** switch the node group to another instance type or availability zone, or request a quota increase.
- **Autoscaler backed off:** restart it after fixing the root cause:
  ```bash
  kubectl -n kube-system rollout restart deployment/cluster-autoscaler
  ```
- **Pod requests do not fit any instance type:** lower the requests or add a larger node group.

**Verify:**
```bash
kubectl get nodes
kubectl get pods -A --field-selector=status.phase=Pending
```
New nodes should join within a few minutes, and Pending pods should drop.

## Rollback
Restore the previous max size after the incident to avoid unnecessary cost:
```bash
aws autoscaling update-auto-scaling-group --auto-scaling-group-name <asg-name> --max-size <previous-max>
```

## Escalation
- **Owner:** platform team
- **Page when:** production pods are Pending for more than 10 minutes and the autoscaler is not adding nodes
- **Escalate to the cloud account owner when:** quota or capacity errors block launches
