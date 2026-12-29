# Linux NTP Clock Skew

## Overview
A host's clock has drifted from the reference time. This breaks TLS certificate validation, Kerberos, token expiry, and distributed systems that depend on timestamps.

**Severity:** SEV2 if it breaks authentication, SEV3 otherwise
**Service:** Time synchronization (chrony or systemd-timesyncd)

## Symptoms
- Authentication fails with `token used before issued` or `certificate is not yet valid`
- Logs show out-of-order timestamps across hosts
- Monitoring shows clock offset above threshold (for example 500 ms)

## Prerequisites
- SSH or SSM access with `sudo`
- Access to the NTP source configured for the environment

## Diagnosis
1. Check synchronization status:
   ```bash
   chronyc tracking
   chronyc sources -v
   ```
2. Confirm the offset and whether the service is running:
   ```bash
   timedatectl status
   sudo systemctl status chronyd --no-pager
   ```
3. Check that the NTP servers are reachable on UDP 123:
   ```bash
   chronyc sources
   nc -zvu <ntp-server> 123
   ```

## Remediation
- **Service stopped:** start and enable it:
  ```bash
  sudo systemctl enable --now chronyd
  ```
- **Large offset that slewing will not fix:** force a step, then restart the service:
  ```bash
  sudo chronyc makestep
  ```
- **NTP server unreachable:** fix the route or security group, or change the source to the environment's reference servers.
- **Virtual machine clock drift:** confirm the hypervisor clock source is set correctly in the instance configuration.

**Verify:**
```bash
chronyc tracking | grep 'System time'
```
The offset should be below 10 ms.

## Rollback
Restore the previous NTP configuration from version control:
```bash
sudo cp /etc/chrony.conf.bak /etc/chrony.conf && sudo systemctl restart chronyd
```
Do not step the clock on a host running database replication without checking that replication handles the jump.

## Escalation
- **Owner:** platform team
- **Page when:** authentication or replication is failing across hosts because of clock skew
- **Escalate to the security team** if the NTP source was changed without approval
