# Kubernetes Pod Stuck in ImagePullBackOff

## Overview
Kubernetes cannot pull the container image for a pod, so the pod never starts. The status alternates between `ErrImagePull` and `ImagePullBackOff`.

**Severity:** SEV2 for a rollout that is blocked, SEV3 for a single pod
**Service:** Any workload pulling from a private or public registry

## Symptoms
- Pod status `ImagePullBackOff` or `ErrImagePull`
- Events include `Failed to pull image "<image>": rpc error ... unauthorized` or `manifest unknown`
- A deployment rollout hangs with some new pods never becoming Ready

## Prerequisites
- `kubectl` access to the namespace
- Read access to the container registry (to confirm the tag exists)
- Access to the namespace's image pull secret

## Diagnosis
1. Get the exact error from the pod events:
   ```bash
   kubectl -n <namespace> describe pod <pod-name> | grep -A3 -i 'failed to pull'
   ```
2. Confirm the image reference the deployment is using:
   ```bash
   kubectl -n <namespace> get deployment <deployment-name> -o jsonpath='{.spec.template.spec.containers[*].image}{"\n"}'
   ```
3. Check that the tag exists in the registry (example for ECR):
   ```bash
   aws ecr describe-images --repository-name <repo> --image-ids imageTag=<tag> --region <region>
   ```
4. Confirm the pull secret is attached to the service account:
   ```bash
   kubectl -n <namespace> get serviceaccount <sa-name> -o jsonpath='{.imagePullSecrets}{"\n"}'
   ```
5. Check whether the secret exists and has not expired:
   ```bash
   kubectl -n <namespace> get secret <pull-secret-name> -o jsonpath='{.metadata.creationTimestamp}{"\n"}'
   ```

## Remediation
- **`manifest unknown` (tag missing):** the CI pipeline did not push the image. Re-run the build pipeline, or deploy a known tag:
  ```bash
  kubectl -n <namespace> set image deployment/<deployment-name> <container>=<registry>/<repo>:<known-good-tag>
  ```
- **`unauthorized` (credentials):** recreate the pull secret with a fresh token:
  ```bash
  kubectl -n <namespace> create secret docker-registry <pull-secret-name> \
    --docker-server=<registry> --docker-username=<user> --docker-password="$REGISTRY_TOKEN" \
    --dry-run=client -o yaml | kubectl -n <namespace> apply -f -
  ```
- **Rate limited by the registry:** wait for the limit window to reset, or configure a pull-through cache.

**Verify:**
```bash
kubectl -n <namespace> rollout status deployment/<deployment-name> --timeout=5m
kubectl -n <namespace> get pods -l app=<app-label>
```

## Rollback
```bash
kubectl -n <namespace> rollout undo deployment/<deployment-name>
```

## Escalation
- **Owner:** the workload's owning team, with the platform team for registry or pull secret issues
- **Page when:** a production rollout is blocked for more than 10 minutes
- **Escalate to registry admins when:** pulls fail for many namespaces at once
