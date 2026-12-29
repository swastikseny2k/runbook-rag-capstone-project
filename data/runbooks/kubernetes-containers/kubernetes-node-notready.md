# Kubernetes Node in NotReady State

## Overview
A worker node has stopped reporting its health to the API server, so its condition is `NotReady`. Pods on it are eventually evicted and rescheduled.

**Severity:** SEV2 for one node, SEV1 if several nodes or a whole zone are affected
**Service:** Cluster nodes (kubelet, container runtime, networking)

## Symptoms
- `kubectl get nodes` shows `NotReady` for one or more nodes
- Node conditions show `Ready False` with reason `KubeletNotReady`, `NodeStatusUnknown`, or `PLEG is not healthy`
- Pods on the node show `Terminating` or `Unknown`

## Prerequisites
- `kubectl` access with `get` and `describe` on nodes
- SSH or SSM access to the node
- Access to the cloud console to check instance status

## Diagnosis
1. Check the node condition and recent events:
   ```bash
   kubectl describe node <node-name> | sed -n '/Conditions/,/Addresses/p'
   kubectl get events --field-selector involvedObject.name=<node-name> --sort-by=.lastTimestamp
   ```
2. On the node, check the kubelet and container runtime:
   ```bash
   sudo systemctl status kubelet --no-pager
   sudo journalctl -u kubelet --since "30 min ago" --no-pager | tail -100
   sudo systemctl status containerd --no-pager
   ```
3. Check resource pressure on the node:
   ```bash
   df -h /
   free -m
   uptime
   ```
4. Confirm the node can reach the API server:
   ```bash
   curl -sk https://<api-server-endpoint>/healthz; echo
   ```

## Remediation
- **Kubelet stopped:** restart it and verify:
  ```bash
  sudo systemctl restart kubelet
  ```
- **Container runtime hung (`PLEG is not healthy`):** restart containerd, then kubelet:
  ```bash
  sudo systemctl restart containerd
  sudo systemctl restart kubelet
  ```
- **Disk full:** free space (for example unused images), then restart kubelet:
  ```bash
  sudo crictl rmi --prune
  ```
- **Instance unrecoverable:** cordon and drain it, then replace the node through the autoscaling group:
  ```bash
  kubectl cordon <node-name>
  kubectl drain <node-name> --ignore-daemonsets --delete-emptydir-data --timeout=5m
  ```

**Verify:**
```bash
kubectl get node <node-name>
```
The node should show `Ready`. Pods should be running on it again or rescheduled to other nodes.

## Rollback
If you cordoned the node and it recovered, uncordon it:
```bash
kubectl uncordon <node-name>
```

## Escalation
- **Owner:** platform team
- **Page when:** any production node is NotReady for more than 5 minutes, or more than one node is NotReady
- **Escalate to the cloud provider when:** the instance is unreachable or the hypervisor reports a fault
