# Kubernetes HorizontalPodAutoscaler Not Scaling

## Overview
The HorizontalPodAutoscaler (HPA) does not add replicas even though load is high, so the service stays under-provisioned.

**Severity:** SEV2 if latency or errors are rising, SEV3 otherwise
**Service:** Any autoscaled Deployment

## Symptoms
- `kubectl get hpa` shows `TARGETS` as `<unknown>/70%` or the current value stays flat under load
- HPA events show `failed to get cpu utilization` or `unable to get metrics`
- Replica count stays at `minReplicas` while CPU is above target

## Prerequisites
- `kubectl` access to the namespace
- Access to check whether `metrics-server` or the custom metrics adapter is running

## Diagnosis
1. Check HPA status and conditions:
   ```bash
   kubectl -n <namespace> get hpa <hpa-name>
   kubectl -n <namespace> describe hpa <hpa-name> | sed -n '/Conditions/,/Events/p'
   ```
2. Confirm the metrics API responds:
   ```bash
   kubectl top pods -n <namespace>
   kubectl get apiservices v1beta1.metrics.k8s.io
   ```
3. Verify the pods define CPU requests (HPA utilization is a percentage of requests):
   ```bash
   kubectl -n <namespace> get deployment <deployment-name> -o jsonpath='{.spec.template.spec.containers[*].resources.requests}{"\n"}'
   ```
4. Check for a stuck scale-down stabilization or max replicas:
   ```bash
   kubectl -n <namespace> get hpa <hpa-name> -o jsonpath='{.spec.maxReplicas} {.status.currentReplicas} {.status.desiredReplicas}{"\n"}'
   ```

## Remediation
- **`metrics-server` unavailable:** restart it and check its logs:
  ```bash
  kubectl -n kube-system rollout restart deployment/metrics-server
  kubectl -n kube-system logs deploy/metrics-server --tail=50
  ```
- **No CPU requests set:** add `resources.requests.cpu` to the Deployment, then apply the manifest.
- **`maxReplicas` too low for current load:** raise it temporarily:
  ```bash
  kubectl -n <namespace> patch hpa <hpa-name> -p '{"spec":{"maxReplicas":20}}'
  ```
- **Cluster has no capacity for new pods:** see the "Pod Pending: Insufficient Resources" runbook.

**Verify:**
```bash
kubectl -n <namespace> get hpa <hpa-name> -w
```
`TARGETS` shows a real value, and `REPLICAS` increases toward the desired count under load.

## Rollback
Restore the previous HPA spec from version control:
```bash
kubectl -n <namespace> apply -f <previous-hpa-manifest>.yaml
```

## Escalation
- **Owner:** the workload's owning team
- **Page when:** latency or error SLOs are breached and the HPA is not scaling
- **Escalate to platform when:** metrics-server or the custom metrics adapter is failing
