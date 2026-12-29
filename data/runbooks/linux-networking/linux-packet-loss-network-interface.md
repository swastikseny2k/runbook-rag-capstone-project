# Packet Loss on a Network Interface

## Overview
A host's network interface is dropping packets, which causes retransmissions, slow responses, and intermittent timeouts. The cause can be a faulty NIC, a full receive buffer, or a congested link.

**Severity:** SEV2 for production hosts, SEV3 otherwise
**Service:** Host network interface

## Symptoms
- Intermittent timeouts with no clear pattern
- `ping` shows occasional loss to the gateway
- Interface error or drop counters increasing

## Prerequisites
- SSH or SSM access with `sudo`
- Ability to view interface metrics in the cloud console or monitoring tool

## Diagnosis
1. Check interface error and drop counters:
   ```bash
   ip -s link show <interface>
   ```
2. Check driver-level statistics:
   ```bash
   sudo ethtool -S <interface> | grep -Ei 'drop|miss|error|fifo' | grep -v ': 0$'
   ```
3. Check for receive buffer drops:
   ```bash
   cat /proc/net/softnet_stat
   netstat -s | grep -i 'receive buffer errors'
   ```
4. Measure loss to the gateway over time:
   ```bash
   ping -c 100 -i 0.2 <gateway-ip> | tail -3
   ```

## Remediation
- **Receive buffer too small:** increase it:
  ```bash
  sudo sysctl -w net.core.rmem_max=16777216
  sudo sysctl -w net.core.netdev_max_backlog=5000
  ```
- **Driver or NIC errors:** update the driver, or move the workload to another host if the NIC is failing.
- **Interface bandwidth exhausted:** check the instance network allowance and move to a larger instance type.
- **Cloud instance issue:** if the counters show loss at the hypervisor level, replace the instance.

**Verify:**
```bash
ip -s link show <interface>
ping -c 100 -i 0.2 <gateway-ip> | tail -3
```
Drop counters should stop increasing, and packet loss should be 0%.

## Rollback
Restore the previous buffer sizes:
```bash
sudo sysctl -w net.core.rmem_max=<previous-value>
```

## Escalation
- **Owner:** platform team
- **Page when:** packet loss affects a production host for more than 10 minutes
- **Escalate to the cloud provider** if the hypervisor or instance network is faulty
