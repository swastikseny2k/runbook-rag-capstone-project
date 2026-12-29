# SSH Connection Timeout

## Overview
Engineers cannot reach a host over SSH. The connection hangs and then times out. The cause is usually network filtering, a stopped SSH daemon, or a host that is overloaded.

**Severity:** SEV3 for one host, SEV2 if it is the only access path for a production host
**Service:** SSH access to Linux hosts

## Symptoms
- `ssh` hangs at `Connecting to <host>` and then reports `Connection timed out`
- `ssh: connect to host <host> port 22: Connection refused` in some cases
- Other services on the host still respond

## Prerequisites
- Access to an alternate path (SSM Session Manager, a bastion, or console access)
- Knowledge of the security group or firewall rules for the host

## Diagnosis
1. Test TCP reachability on port 22 from your location:
   ```bash
   nc -zv -w 5 <host> 22
   ```
2. Verbose SSH output shows where it stops:
   ```bash
   ssh -vvv -o ConnectTimeout=10 <user>@<host>
   ```
3. From the host (through SSM or console), check the SSH daemon:
   ```bash
   sudo systemctl status sshd --no-pager
   sudo ss -tlnp | grep ':22'
   ```
4. Check host load and memory, since an overloaded host can accept TCP but stall SSH:
   ```bash
   uptime
   free -m
   ```
5. Check firewall rules on the host:
   ```bash
   sudo iptables -S | grep -E 'dport 22|DROP|REJECT' | head -20
   ```

## Remediation
- **SSH daemon stopped:** start it:
  ```bash
  sudo systemctl start sshd
  ```
- **Firewall blocking your source:** add an allow rule for the bastion or your IP range, through the security group or host firewall.
- **Host overloaded:** follow the "High Load Average" runbook, then retry.
- **Connection limit (`MaxStartups`) reached:** raise it in `/etc/ssh/sshd_config` only if the host is under legitimate load, then reload:
  ```bash
  sudo systemctl reload sshd
  ```

**Verify:**
```bash
ssh -o ConnectTimeout=10 <user>@<host> 'hostname'
```
The command should return the host name.

## Rollback
Remove any temporary firewall rule after access is restored. Restore the previous `sshd_config` from version control if you changed it.

## Escalation
- **Owner:** platform team for hosts and access rules
- **Page when:** a production host is unreachable and there is no alternate access path
- **Escalate to security** if an access rule was changed without a change record
