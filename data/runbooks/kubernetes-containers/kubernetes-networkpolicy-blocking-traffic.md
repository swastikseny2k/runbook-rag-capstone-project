# Kubernetes NetworkPolicy Blocking Traffic

## Overview
A new or changed NetworkPolicy blocks legitimate traffic between pods, so a service cannot reach its dependency. Connections time out rather than being refused.

**Severity:** SEV2 for production, SEV3 for non-critical services
**Service:** Cluster networking (NetworkPolicy via Calico, Cilium, or equivalent)

## Symptoms
- Requests between two services time out after a policy change
- `curl` from one pod to another hangs with no response
- Deploying a new NetworkPolicy coincides with the failure

## Prerequisites
- `kubectl` access to both namespaces
- Read access to NetworkPolicy manifests in version control

## Diagnosis
1. List policies that select the affected pods:
   ```bash
   kubectl -n <namespace> get networkpolicy
   kubectl -n <namespace> describe networkpolicy <policy-name>
   ```
2. Test connectivity from a client pod to the target:
   ```bash
   kubectl -n <client-namespace> run nettest --rm -it --image=nicolaka/netshoot --restart=Never -- \
     nc -zv <target-service>.<target-namespace>.svc.cluster.local <port>
   ```
3. Check the labels on the client pod against the policy's selector:
   ```bash
   kubectl -n <client-namespace> get pod <client-pod> --show-labels
   kubectl get namespace <client-namespace> --show-labels
   ```
4. Check for a default-deny policy in the target namespace:
   ```bash
   kubectl -n <target-namespace> get networkpolicy -o jsonpath='{range .items[*]}{.metadata.name}{" "}{.spec.podSelector}{"\n"}{end}'
   ```

## Remediation
- **Missing ingress rule:** add an allow rule for the client's labels and port, then apply it:
  ```bash
  kubectl -n <target-namespace> apply -f allow-<client>-to-<target>.yaml
  ```
- **Label mismatch:** correct the selector or the pod label, then redeploy.
- **Namespace selector missing:** add `namespaceSelector` to the rule if the client is in another namespace.
- **Emergency:** delete the most recent policy to restore traffic, then fix it properly:
  ```bash
  kubectl -n <target-namespace> delete networkpolicy <policy-name>
  ```

**Verify:**
```bash
kubectl -n <client-namespace> run nettest --rm -it --image=nicolaka/netshoot --restart=Never -- \
  nc -zv <target-service>.<target-namespace>.svc.cluster.local <port>
```
The connection should succeed, and the service error rate should drop.

## Rollback
Reapply the previous policy from version control if the new one causes new problems:
```bash
kubectl -n <target-namespace> apply -f <previous-policy>.yaml
```

## Escalation
- **Owner:** the team that changed the policy, with the platform team for the CNI
- **Page when:** a production service cannot reach a critical dependency for more than 5 minutes
- **Escalate to security when:** a policy was removed without a change record
