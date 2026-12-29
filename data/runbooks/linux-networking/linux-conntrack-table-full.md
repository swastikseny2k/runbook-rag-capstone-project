# Linux Connection Tracking Table Full

## Overview
The kernel's connection tracking table (nf_conntrack) is full, so new connections through NAT or stateful firewall rules are dropped. Kernel logs show `nf_conntrack: table full, dropping packet`.

**Severity:** SEV1 for gateways or NAT hosts, SEV2 otherwise
**Service:** NAT gateways, Kubernetes nodes, and stateful firewalls

## Symptoms
- Intermittent connection failures across the host, often under load
- Kernel log shows `nf_conntrack: table full, dropping packet`
- Connections that worked before start timing out

## Prerequisites
- SSH or SSM access with `sudo`

## Diagnosis
1. Compare current entries with the limit:
   ```bash
   sudo sysctl net.netfilter.nf_conntrack_count net.netfilter.nf_conntrack_max
   ```
2. Confirm the drops in the kernel log:
   ```bash
   sudo dmesg -T | grep -i conntrack | tail -10
   ```
3. Look at the states that hold entries:
   ```bash
   sudo conntrack -L 2>/dev/null | awk '{print $4}' | sort | uniq -c | sort -rn | head
   ```

## Remediation
- **Table too small for the traffic:** raise the maximum:
  ```bash
  sudo sysctl -w net.netfilter.nf_conntrack_max=524288
  ```
- **Long timeouts holding entries:** shorten the established timeout:
  ```bash
  sudo sysctl -w net.netfilter.nf_conntrack_tcp_timeout_established=86400
  ```
- **Persist** both values in `/etc/sysctl.d/99-conntrack.conf` after the incident. Check that the hash table size is also adequate, because the table needs memory proportional to its maximum.

**Verify:**
```bash
sudo sysctl net.netfilter.nf_conntrack_count net.netfilter.nf_conntrack_max
sudo dmesg -T | grep -c 'table full'
```
The count should sit below 70% of the maximum, and new `table full` messages should stop.

## Rollback
Restore the previous values:
```bash
sudo sysctl -w net.netfilter.nf_conntrack_max=<previous-value>
```
Keep the memory impact in mind, since a larger table uses more kernel memory.

## Escalation
- **Owner:** network team for gateways, platform team for Kubernetes nodes
- **Page when:** packet drops from the table full condition affect production traffic
- **Escalate to the security team** if the entries are caused by a flood of new connections
