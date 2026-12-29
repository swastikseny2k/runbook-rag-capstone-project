# Kubernetes Secret Mount Failure

## Overview
A pod cannot start because a Secret it references as a volume or environment variable is missing, misnamed, or in the wrong namespace.

**Severity:** SEV2 for production services that cannot start, SEV3 otherwise
**Service:** Any workload that consumes Secrets

## Symptoms
- Pod stuck in `ContainerCreating` or `CreateContainerConfigError`
- Events show `MountVolume.SetUp failed for volume "<name>" : secret "<secret-name>" not found`
- Or `Error: couldn't find key <key> in Secret <namespace>/<secret-name>`

## Prerequisites
- `kubectl` access to the namespace
- Permission to read Secret metadata (not values) in the namespace

## Diagnosis
1. Read the exact error from the pod events:
   ```bash
   kubectl -n <namespace> describe pod <pod-name> | grep -A2 -Ei 'mountvolume|createcontainerconfigerror'
   ```
2. Confirm the Secret exists in the same namespace:
   ```bash
   kubectl -n <namespace> get secret <secret-name>
   ```
3. Check which keys the Secret contains, without printing values:
   ```bash
   kubectl -n <namespace> get secret <secret-name> -o jsonpath='{.data}' | python3 -c 'import sys,json; print(list(json.load(sys.stdin).keys()))'
   ```
4. Check the references in the pod spec match the Secret name and key:
   ```bash
   kubectl -n <namespace> get pod <pod-name> -o yaml | grep -A3 -E 'secretName|secretKeyRef'
   ```
5. If the Secret is created by an external operator, check its sync status:
   ```bash
   kubectl -n <namespace> get externalsecret <name> -o jsonpath='{.status.conditions}{"\n"}'
   ```

## Remediation
- **Secret missing:** create it from the source of truth (for example Vault or the sealed secret), or force the operator to resync:
  ```bash
  kubectl -n <namespace> annotate externalsecret <name> force-sync=$(date +%s) --overwrite
  ```
- **Key name mismatch:** correct the `secretKeyRef` in the manifest and redeploy.
- **Optional flag missing:** if the Secret is genuinely optional, set `optional: true` on the reference. Do not do this for required credentials.

**Verify:**
```bash
kubectl -n <namespace> get pods -l app=<app-label>
```
The pod should move to `Running`, and its events should show no mount errors.

## Rollback
Remove any temporary Secret you created and restore the previous Secret from the source of truth. Avoid storing secret values in shell history or tickets.

## Escalation
- **Owner:** the workload's owning team
- **Page when:** a production deploy is blocked by a missing Secret
- **Escalate to the security or secrets platform team when:** the Secret sync operator is failing or the source secret is missing from the vault
