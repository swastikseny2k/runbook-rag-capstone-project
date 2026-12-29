# Kubernetes CoreDNS Resolution Failure

## Overview
Pods cannot resolve service names or external hostnames because CoreDNS is unhealthy, overloaded, or misconfigured. Many services fail at once.

**Severity:** SEV1 when it affects the whole cluster
**Service:** Cluster DNS (CoreDNS in `kube-system`)

## Symptoms
- Application logs show `dial tcp: lookup <service>.<namespace>.svc.cluster.local: no such host`
- `nslookup` from inside a pod times out or returns `SERVFAIL`
- CoreDNS pods are `CrashLoopBackOff`, or `Running` with high CPU and rising latency

## Prerequisites
- Cluster-admin or equivalent access to `kube-system`
- Ability to run a debug pod in the affected namespace

## Diagnosis
1. Check CoreDNS pod health:
   ```bash
   kubectl -n kube-system get pods -l k8s-app=kube-dns -o wide
   kubectl -n kube-system top pods -l k8s-app=kube-dns
   ```
2. Look for errors in CoreDNS logs:
   ```bash
   kubectl -n kube-system logs -l k8s-app=kube-dns --tail=100 | grep -Ei 'error|timeout|SERVFAIL|plugin/loop'
   ```
3. Test resolution from a temporary pod:
   ```bash
   kubectl run dnstest --rm -it --image=busybox:1.36 --restart=Never -- nslookup kubernetes.default
   ```
4. Confirm the kube-dns Service has endpoints:
   ```bash
   kubectl -n kube-system get endpoints kube-dns
   ```
5. Check the pod DNS config for ndots or search-path problems:
   ```bash
   kubectl -n <namespace> exec <pod-name> -- cat /etc/resolv.conf
   ```

## Remediation
- **Pods crashing or OOM:** raise CoreDNS memory limits, then restart:
  ```bash
  kubectl -n kube-system set resources deployment/coredns --limits=memory=256Mi
  kubectl -n kube-system rollout restart deployment/coredns
  ```
- **`plugin/loop` detected:** a node's resolv.conf points back to a CoreDNS pod. Fix the node's `/etc/resolv.conf` upstream, then restart CoreDNS.
- **Overloaded by a noisy client:** enable NodeLocal DNSCache or scale CoreDNS replicas:
  ```bash
  kubectl -n kube-system scale deployment/coredns --replicas=4
  ```

**Verify:**
```bash
kubectl run dnstest --rm -it --image=busybox:1.36 --restart=Never -- nslookup kubernetes.default
```
The lookup should return the cluster IP within a few hundred milliseconds.

## Rollback
```bash
kubectl -n kube-system rollout undo deployment/coredns
```
Revert any ConfigMap change by reapplying the previous version from version control.

## Escalation
- **Owner:** platform team
- **Page immediately when:** DNS fails cluster-wide or for more than two critical services
- **Escalate to networking when:** upstream DNS servers are unreachable from nodes
