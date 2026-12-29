# Container Registry Rate Limit Reached

## Overview
Image pulls or pushes are being rejected because the registry's rate limit has been reached. Builds and node image pulls fail, and autoscaling new nodes can fail too.

**Severity:** SEV2 if production pulls are failing, SEV3 for builds only
**Service:** Container registry (Docker Hub, or a cloud registry with request quotas)

## Symptoms
- Pull errors: `toomanyrequests: You have reached your pull rate limit`
- CI builds fail on base image pulls
- New Kubernetes pods fail with `ImagePullBackOff` at the same time

## Prerequisites
- Access to the registry account settings
- Access to CI and cluster configuration for image sources

## Diagnosis
1. Check the rate limit headers from the registry:
   ```bash
   TOKEN=$(curl -s "https://auth.docker.io/token?service=registry.docker.io&scope=repository:ratelimitpreview/test:pull" | python3 -c 'import sys,json;print(json.load(sys.stdin)["token"])')
   curl -sI -H "Authorization: Bearer $TOKEN" https://registry-1.docker.io/v2/ratelimitpreview/test/manifests/latest | grep -i ratelimit
   ```
2. Identify which pipelines or nodes pull the most images:
   ```bash
   kubectl get pods -A -o jsonpath='{range .items[*]}{.spec.containers[*].image}{"\n"}{end}' | sort | uniq -c | sort -rn | head -15
   ```
3. Check CI logs for the job that started the failures.

## Remediation
- **Authenticate pulls** with an account that has a higher limit, using a pull secret:
  ```bash
  kubectl -n <namespace> create secret docker-registry regcred --docker-server=docker.io --docker-username=<user> --docker-password="$DOCKERHUB_TOKEN"
  ```
- **Set up a pull-through cache** in your own registry, and point builds and nodes at it.
- **Reduce pulls:** cache base images in the CI runner, and avoid pulling images on every job.
- **Immediate relief for pods:** retry after the window resets, or use an image already on the node.

**Verify:**
```bash
kubectl -n <namespace> get pods -l app=<app-label>
```
Pods should move to `Running`, and CI builds should complete base image pulls.

## Rollback
Remove the pull secret if the credentials are later revoked, and point images back to the original registry once the cache is stable.

## Escalation
- **Owner:** platform team
- **Page when:** production pulls are blocked for more than 10 minutes
- **Escalate to the registry administrators** for account or quota changes
