# Kubernetes Service Has No Endpoints

## Overview
A Service has no endpoints, so requests to it fail. This happens when its selector matches no pods, or when the matching pods are not Ready.

**Severity:** SEV2 for a production service, SEV3 otherwise
**Service:** Any Service resource

## Symptoms
- Requests to the Service return `connection refused` or time out
- `kubectl get endpoints <service>` shows `<none>`
- Ingress returns 503 for the backing service

## Prerequisites
- `kubectl` access to the namespace

## Diagnosis
1. Check the Service endpoints:
   ```bash
   kubectl -n <namespace> get endpoints <service-name>
   ```
2. Compare the Service selector with pod labels:
   ```bash
   kubectl -n <namespace> get service <service-name> -o jsonpath='{.spec.selector}{"\n"}'
   kubectl -n <namespace> get pods --show-labels
   ```
3. Check whether the matching pods are Ready:
   ```bash
   kubectl -n <namespace> get pods -l <key>=<value> -o wide
   ```
4. Confirm the target port matches the container port:
   ```bash
   kubectl -n <namespace> get service <service-name> -o jsonpath='{.spec.ports}{"\n"}'
   ```

## Remediation
- **Selector mismatch (for example after a label change):** correct the Service selector or the pod labels, then apply:
  ```bash
  kubectl -n <namespace> patch service <service-name> -p '{"spec":{"selector":{"app":"<correct-label>"}}}'
  ```
- **Pods not Ready:** fix the readiness issue (see "Pod Readiness Probe Failing").
- **No pods running:** the deployment may be scaled to zero or failing. Check and scale if needed:
  ```bash
  kubectl -n <namespace> get deployment <deployment-name>
  kubectl -n <namespace> scale deployment/<deployment-name> --replicas=3
  ```
- **Port mismatch:** correct `targetPort` in the Service.

**Verify:**
```bash
kubectl -n <namespace> get endpoints <service-name>
```
The endpoint list should show pod IPs and ports.

## Rollback
Restore the previous Service manifest from version control:
```bash
kubectl -n <namespace> apply -f <previous-service>.yaml
```

## Escalation
- **Owner:** the workload's owning team
- **Page when:** a production Service has no endpoints for more than 5 minutes
- **Escalate to platform when:** the Service is managed by a shared Helm chart or controller that changed labels across many services
