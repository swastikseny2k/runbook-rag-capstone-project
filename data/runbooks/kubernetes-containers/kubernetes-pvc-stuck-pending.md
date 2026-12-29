# Kubernetes PersistentVolumeClaim Stuck in Pending

## Overview
A PersistentVolumeClaim (PVC) stays in `Pending` because no matching PersistentVolume is available or the StorageClass cannot provision one. Pods that mount it stay in `Pending` too.

**Severity:** SEV2 for stateful production services, SEV3 for batch or dev workloads
**Service:** Stateful workloads (databases, queues, file-backed apps)

## Symptoms
- `kubectl get pvc` shows `STATUS: Pending` for more than a few minutes
- Pods show `FailedScheduling` with `pod has unbound immediate PersistentVolumeClaims`
- PVC events show `waiting for a volume to be created` or `storageclass.storage.k8s.io "<name>" not found`

## Prerequisites
- `kubectl` access to the namespace and read access to cluster-scoped StorageClasses and PersistentVolumes
- Cloud console or CLI access to the storage provider (for example EBS or the CSI driver)

## Diagnosis
1. Check the PVC and its events:
   ```bash
   kubectl -n <namespace> get pvc <pvc-name>
   kubectl -n <namespace> describe pvc <pvc-name> | sed -n '/Events/,$p'
   ```
2. Confirm the StorageClass exists and is the default if none is specified:
   ```bash
   kubectl get storageclass
   kubectl -n <namespace> get pvc <pvc-name> -o jsonpath='{.spec.storageClassName}{"\n"}'
   ```
3. Check the CSI provisioner pods for errors:
   ```bash
   kubectl -n kube-system get pods -l app.kubernetes.io/name=aws-ebs-csi-driver
   kubectl -n kube-system logs deploy/ebs-csi-controller -c csi-provisioner --tail=100
   ```
4. Check whether the cloud provider has hit a volume quota:
   ```bash
   aws ec2 describe-volumes --filters Name=status,Values=creating --region <region> --query 'length(Volumes)'
   ```

## Remediation
- **Missing StorageClass:** create the StorageClass the PVC references, or change the PVC to an existing one (requires a new PVC because `storageClassName` is immutable).
- **Wrong availability zone:** the node and volume are in different zones. Use a StorageClass with `volumeBindingMode: WaitForFirstConsumer`, then recreate the PVC.
- **Provider quota reached:** request a quota increase from the cloud account owner.
- **CSI controller down:** restart it:
  ```bash
  kubectl -n kube-system rollout restart deployment/ebs-csi-controller
  ```

**Verify:**
```bash
kubectl -n <namespace> get pvc <pvc-name>
```
The status should be `Bound`, and the dependent pod should move to `Running`.

## Rollback
Do not delete a PVC that holds data. If you recreated it, restore data from the latest snapshot before cutting over. Keep the old PVC until the new one is verified.

## Escalation
- **Owner:** the workload's owning team, with the storage or platform team for provisioner issues
- **Page when:** a stateful production service cannot start
- **Escalate to the cloud account owner when:** quota or IAM errors block volume creation
