# Kubernetes Deployment Rollout Stuck

## Overview
A `kubectl rollout` for a Deployment does not finish. New pods do not become Ready, and the controller waits instead of completing the update. Old pods remain.

**Severity:** SEV2 for production, SEV3 otherwise
**Service:** Any Deployment-managed workload

## Symptoms
- `kubectl rollout status` prints `Waiting for deployment "<name>" rollout to finish: 1 out of 3 new replicas have been updated...` and never finishes
- New ReplicaSet has pods that are `Pending`, `CrashLoopBackOff`, or `Running` but not Ready
- Progress deadline exceeded condition appears: `ProgressDeadlineExceeded`

## Prerequisites
- `kubectl` access to the namespace
- Knowledge of the last known good revision

## Diagnosis
1. Check rollout status and conditions:
   ```bash
   kubectl -n <namespace> rollout status deployment/<deployment-name> --timeout=10s
   kubectl -n <namespace> describe deployment <deployment-name> | sed -n '/Conditions/,/OldReplicaSets/p'
   ```
2. List ReplicaSets to compare old and new:
   ```bash
   kubectl -n <namespace> get rs -l app=<app-label> --sort-by=.metadata.creationTimestamp
   ```
3. Find the pods from the new ReplicaSet and check why they are not Ready:
   ```bash
   kubectl -n <namespace> get pods -l app=<app-label> --sort-by=.metadata.creationTimestamp
   kubectl -n <namespace> describe pod <new-pod-name> | sed -n '/Events/,$p'
   ```
4. Check the rollout history for the revision that was deployed:
   ```bash
   kubectl -n <namespace> rollout history deployment/<deployment-name>
   ```

## Remediation
- **New pods failing (CrashLoopBackOff, ImagePullBackOff, probe failures):** fix the cause, or roll back (see below). Stuck rollouts do not fix themselves.
- **Pods blocked by insufficient capacity:** see "Pod Pending: Insufficient CPU or Memory."
- **Rollout blocked by a PodDisruptionBudget:** check the budget and temporarily allow more unavailable pods if the service can tolerate it:
  ```bash
  kubectl -n <namespace> get pdb
  ```

**Verify:**
```bash
kubectl -n <namespace> rollout status deployment/<deployment-name> --timeout=5m
```
The command should print `successfully rolled out`.

## Rollback
```bash
kubectl -n <namespace> rollout undo deployment/<deployment-name>
kubectl -n <namespace> rollout status deployment/<deployment-name> --timeout=5m
```
To return to a specific revision, use `kubectl rollout undo ... --to-revision=<n>`.

## Escalation
- **Owner:** the workload's owning team
- **Page when:** a production rollout is stuck for more than 10 minutes and the rollback does not complete
- **Escalate to platform when:** the stall comes from cluster capacity or admission webhooks
