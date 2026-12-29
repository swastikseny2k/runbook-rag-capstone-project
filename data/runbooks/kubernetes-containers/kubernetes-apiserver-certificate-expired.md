# Kubernetes API Server Certificate Expired

## Overview
A TLS certificate used by the API server, kubelets, or etcd has expired. Clients fail with x509 errors and the cluster may stop accepting requests.

**Severity:** SEV1
**Service:** Control plane certificates (kube-apiserver, kubelet, etcd)

## Symptoms
- `kubectl` returns `x509: certificate has expired or is not yet valid`
- kubelets on nodes log `certificate has expired` and go `NotReady`
- Controllers fail with TLS handshake errors

## Prerequisites
- Root or sudo access to control plane nodes
- Access to the cluster CA private key or the `kubeadm` tooling
- Change approval, because this is a control plane operation

## Diagnosis
1. Check the expiry dates of control plane certificates:
   ```bash
   sudo kubeadm certs check-expiration
   ```
2. Check the API server certificate directly:
   ```bash
   echo | openssl s_client -connect <api-server-host>:6443 2>/dev/null | openssl x509 -noout -dates
   ```
3. Check the kubelet client certificate on a node:
   ```bash
   sudo openssl x509 -in /var/lib/kubelet/pki/kubelet-client-current.pem -noout -enddate
   ```
4. Check the apiserver logs for the failing certificate:
   ```bash
   sudo crictl logs $(sudo crictl ps --name kube-apiserver -q) 2>&1 | grep -i certificate | tail -20
   ```

## Remediation
- **Control plane certificates expired:** renew them on each control plane node, one node at a time:
  ```bash
  sudo kubeadm certs renew all
  sudo systemctl restart kubelet
  ```
  Then restart the static pods by moving their manifests out of `/etc/kubernetes/manifests` and back in, or by restarting kubelet.
- **Kubelet certificate expired:** delete the kubelet client certificate so the node requests a new one, then restart kubelet:
  ```bash
  sudo rm /var/lib/kubelet/pki/kubelet-client-current.pem
  sudo systemctl restart kubelet
  ```
  Approve pending CSRs if rotation requires it:
  ```bash
  kubectl certificate approve <csr-name>
  ```

**Verify:**
```bash
sudo kubeadm certs check-expiration
kubectl get nodes
```
All certificates should show a future expiry date, and all nodes should be `Ready`.

## Rollback
Keep copies of the old certificates before renewing:
```bash
sudo cp -a /etc/kubernetes/pki /root/pki-backup-$(date +%F)
```
Restore the backup if the renewed certificates do not work. Restarting the control plane during an incident needs an incident commander's approval.

## Escalation
- **Owner:** platform team
- **Page immediately:** this is always a SEV1 once the API server rejects clients
- **Escalate to security when:** the expiry was not caused by normal rotation, because that may indicate tampering
