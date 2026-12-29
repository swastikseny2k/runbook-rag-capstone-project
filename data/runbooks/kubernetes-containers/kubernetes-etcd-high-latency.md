# Kubernetes etcd High Latency

## Overview
etcd is slow to commit writes or serve reads, which makes the API server slow and causes timeouts for kubectl, controllers, and scheduling.

**Severity:** SEV1 when the API server is timing out, SEV2 when latency is elevated
**Service:** Control plane (etcd, kube-apiserver)

## Symptoms
- `kubectl` commands take several seconds or time out with `etcdserver: request timed out`
- API server logs show `apply request took too long` or `wal fsync duration` warnings
- Controllers lag, and new pods take a long time to schedule

## Prerequisites
- Access to control plane nodes or the managed control plane metrics
- `etcdctl` with TLS certificates for the cluster

## Diagnosis
1. Check etcd member health and endpoint latency:
   ```bash
   ETCDCTL_API=3 etcdctl --endpoints=<etcd-endpoints> \
     --cacert=/etc/kubernetes/pki/etcd/ca.crt \
     --cert=/etc/kubernetes/pki/etcd/server.crt \
     --key=/etc/kubernetes/pki/etcd/server.key \
     endpoint health --write-out=table
   ```
2. Check the database size and whether compaction is keeping up:
   ```bash
   ETCDCTL_API=3 etcdctl endpoint status --write-out=table  # same TLS flags as above
   ```
3. Check disk latency on the etcd nodes, because etcd is sensitive to fsync time:
   ```bash
   sudo iostat -x 1 5
   sudo journalctl -u etcd --since "30 min ago" | grep -i 'took too long' | tail -20
   ```
4. Check whether a leader election is happening repeatedly:
   ```bash
   ETCDCTL_API=3 etcdctl endpoint status --cluster --write-out=table  # same TLS flags
   ```

## Remediation
- **Database too large:** compact history and defragment one member at a time:
  ```bash
  REV=$(ETCDCTL_API=3 etcdctl endpoint status --write-out=json | python3 -c 'import sys,json;print(json.load(sys.stdin)[0]["Status"]["header"]["revision"])')
  ETCDCTL_API=3 etcdctl compact "$REV"
  ETCDCTL_API=3 etcdctl defrag --endpoints=<member-endpoint>
  ```
- **Slow disk:** move etcd to a faster volume class (for example provisioned IOPS SSD) during a maintenance window.
- **Noisy neighbor or CPU starvation:** raise the etcd node's CPU allocation or move control plane pods to dedicated nodes.
- **Excessive writes from a controller:** find the object type causing churn with the API audit log, then fix the controller.

**Verify:**
```bash
ETCDCTL_API=3 etcdctl endpoint health --cluster --write-out=table  # same TLS flags
kubectl get nodes
```
All members should be `healthy` with latency under 100 ms, and `kubectl` should respond within a second.

## Rollback
Compaction and defragmentation cannot be reversed. Take a snapshot before any maintenance:
```bash
ETCDCTL_API=3 etcdctl snapshot save /backup/etcd-$(date +%F).db  # same TLS flags
```
If a disk change caused the problem, revert to the previous volume using the snapshot.

## Escalation
- **Owner:** platform team
- **Page immediately when:** the API server is timing out for kubectl or controllers
- **Escalate to the cloud provider when:** the managed control plane or disk is degraded
