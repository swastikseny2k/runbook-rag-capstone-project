# Kubernetes ConfigMap Changes Not Applied

## Overview
A ConfigMap was updated, but running pods still use the old values. Pods read ConfigMap values at startup (as environment variables) or only refresh mounted files after a delay.

**Severity:** SEV3, or SEV2 if a fix for an incident is waiting on the change
**Service:** Any workload that reads configuration from a ConfigMap

## Symptoms
- The ConfigMap in the cluster shows the new value, but application behavior does not change
- Pods were started before the ConfigMap change
- Environment variables in running pods show the old value

## Prerequisites
- `kubectl` access to the namespace
- Access to the deployment's manifest in version control

## Diagnosis
1. Confirm the ConfigMap has the new value:
   ```bash
   kubectl -n <namespace> get configmap <configmap-name> -o jsonpath='{.data.<key>}{"\n"}'
   ```
2. Check how the deployment consumes it (environment variable or volume):
   ```bash
   kubectl -n <namespace> get deployment <deployment-name> -o yaml | grep -B2 -A3 configMap
   ```
3. Check the value inside a running pod:
   ```bash
   kubectl -n <namespace> exec <pod-name> -- printenv <ENV_VAR_NAME>
   ```
4. Check the pod age against the ConfigMap change time:
   ```bash
   kubectl -n <namespace> get pod <pod-name> -o jsonpath='{.metadata.creationTimestamp}{"\n"}'
   kubectl -n <namespace> get configmap <configmap-name> -o jsonpath='{.metadata.managedFields[-1].time}{"\n"}'
   ```

## Remediation
- **Consumed as environment variables:** pods must restart to see the change:
  ```bash
  kubectl -n <namespace> rollout restart deployment/<deployment-name>
  ```
- **Consumed as a mounted volume:** kubelet refreshes files within about a minute. If the application caches them, restart the application process or the pods.
- **Change not in the ConfigMap at all:** the GitOps sync may have failed. Check the sync controller status (for example Argo CD) and resync.
- **Need repeatable restarts on change:** add a checksum annotation of the ConfigMap to the pod template in the Helm chart or manifest, so future changes trigger a rollout.

**Verify:**
```bash
kubectl -n <namespace> exec deploy/<deployment-name> -- printenv <ENV_VAR_NAME>
```
The value should match the ConfigMap, and the application should show the new behavior.

## Rollback
Restore the previous ConfigMap from version control and restart the deployment:
```bash
kubectl -n <namespace> apply -f <previous-configmap>.yaml
kubectl -n <namespace> rollout restart deployment/<deployment-name>
```

## Escalation
- **Owner:** the workload's owning team
- **Page when:** a configuration change needed for an active incident has not taken effect after 15 minutes
- **Escalate to platform when:** the GitOps sync is failing across multiple applications
