# Kubernetes Ingress Returning 502 Bad Gateway

## Overview
The ingress controller accepts requests but cannot get a valid response from the backend pods. Users see `502 Bad Gateway`.

**Severity:** SEV1 if the main production ingress is affected, SEV2 for a single service
**Service:** Ingress controller (for example NGINX Ingress) and backend services

## Symptoms
- HTTP 502 responses from the ingress load balancer
- Controller logs show `connect() failed (111: Connection refused) while connecting to upstream`
- Or `upstream prematurely closed connection`

## Prerequisites
- `kubectl` access to the ingress namespace and the application namespace
- Access to the ingress controller logs and load balancer metrics

## Diagnosis
1. Confirm the Ingress has backend endpoints:
   ```bash
   kubectl -n <namespace> get ingress <ingress-name>
   kubectl -n <namespace> get endpoints <service-name>
   ```
2. Check the backend pods are Ready:
   ```bash
   kubectl -n <namespace> get pods -l app=<app-label>
   ```
3. Read the ingress controller logs for the upstream error:
   ```bash
   kubectl -n ingress-nginx logs -l app.kubernetes.io/component=controller --tail=200 | grep -E ' 502 |upstream'
   ```
4. Compare the Service target port with the container port:
   ```bash
   kubectl -n <namespace> get service <service-name> -o jsonpath='{.spec.ports}{"\n"}'
   kubectl -n <namespace> get deployment <deployment-name> -o jsonpath='{.spec.template.spec.containers[*].ports}{"\n"}'
   ```
5. Check whether the backend closes keep-alive connections earlier than the proxy expects:
   ```bash
   kubectl -n <namespace> exec deploy/<deployment-name> -- curl -sI localhost:<port>/healthz
   ```

## Remediation
- **No endpoints (pods not Ready):** fix the readiness issue first. See "Pod Readiness Probe Failing."
- **Port mismatch:** correct the Service `targetPort`, then apply:
  ```bash
  kubectl -n <namespace> patch service <service-name> -p '{"spec":{"ports":[{"port":80,"targetPort":<container-port>}]}}'
  ```
- **Keep-alive timeout mismatch:** raise the backend keep-alive timeout above the proxy's `upstream-keepalive-timeout` value, then restart the backend.
- **Controller overloaded:** scale the controller:
  ```bash
  kubectl -n ingress-nginx scale deployment/ingress-nginx-controller --replicas=4
  ```

**Verify:**
```bash
curl -sI https://<host>/healthz | head -1
```
The response should be `HTTP/2 200`, and the 502 rate on the dashboard should return to baseline.

## Rollback
```bash
kubectl -n <namespace> apply -f <previous-service-or-ingress-manifest>.yaml
```

## Escalation
- **Owner:** the application team for backend failures, the platform team for the ingress controller
- **Page when:** a production ingress returns more than 5% 502s for 5 minutes
- **Escalate to networking when:** the load balancer itself returns 502 without reaching the cluster
