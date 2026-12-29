# Kubernetes Pod Pending: Insufficient CPU or Memory

## Overview
The scheduler cannot place a pod because no node has enough free CPU or memory to satisfy its requests. The pod stays `Pending`.

**Severity:** SEV2 if production capacity is short, SEV3 otherwise
**Service:** Cluster capacity and any scheduled workload

## Symptoms
- Pods stay in `Pending` for many minutes
- Events show `0/12 nodes are available: 12 Insufficient cpu.` or `Insufficient memory`
- HPA or deployment cannot reach desired replica count

## Prerequisites
- `kubectl` access to read nodes and pods
- Access to the cluster autoscaler logs or cloud autoscaling group

## Diagnosis
1. Read the scheduling failure from the pod events:
   ```bash
   kubectl -n <namespace> describe pod <pod-name> | sed -n '/Events/,$p'
   ```
2. Check allocatable capacity and current requests per node:
   ```bash
   kubectl describe nodes | grep -A6 'Allocated resources' | head -80
   ```
3. Check whether the cluster autoscaler is active and what it reports:
   ```bash
   kubectl -n kube-system logs deploy/cluster-autoscaler --tail=100 | grep -Ei 'scale|pending|backoff|error'
   ```
4. Check whether a recent deployment raised requests unexpectedly:
   ```bash
   kubectl -n <namespace> get deployment <deployment-name> -o jsonpath='{.spec.template.spec.containers[*].resources}{"\n"}'
   ```

## Remediation
- **Autoscaler not adding nodes:** check the node group's max size and cloud quota, then raise the max:
  ```bash
  aws autoscaling describe-auto-scaling-groups --auto-scaling-group-names <asg-name> --query 'AutoScalingGroups[0].MaxSize'
  aws autoscaling update-auto-scaling-group --auto-scaling-group-name <asg-name> --max-size 20
  ```
- **Requests too high:** lower requests to match observed usage (check with `kubectl top pods`), then apply the manifest.
- **Low-priority workloads holding capacity:** scale them down temporarily to free space for production pods.

**Verify:**
```bash
kubectl -n <namespace> get pods -l app=<app-label> -w
```
Pods should move from `Pending` to `Running` within a few minutes of new capacity joining.

## Rollback
Restore the original node group max size and resource requests once load returns to normal. Leaving larger node groups running increases cost.

## Escalation
- **Owner:** platform team
- **Page when:** production pods have been Pending for more than 10 minutes
- **Escalate to the cloud account owner when:** the autoscaling group cannot launch instances because of quota or capacity errors
