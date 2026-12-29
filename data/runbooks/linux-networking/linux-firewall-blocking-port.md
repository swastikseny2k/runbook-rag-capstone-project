# Firewall Rule Blocking a Service Port

## Overview
A host firewall (iptables, nftables, or firewalld) or cloud security group is blocking traffic to a service port. The service runs, but clients cannot reach it.

**Severity:** SEV2 for production, SEV3 for internal tools
**Service:** Host firewall and cloud network controls

## Symptoms
- Clients time out connecting to a port that the service is listening on
- `ss -tlnp` shows the service listening, but `nc` from another host fails
- The issue started after a firewall or security group change

## Prerequisites
- SSH or SSM access with `sudo`
- Access to the cloud security group configuration

## Diagnosis
1. Confirm the service listens on all interfaces:
   ```bash
   sudo ss -tlnp | grep ':<port>'
   ```
2. Test from the client side:
   ```bash
   nc -zv -w 5 <host> <port>
   ```
3. Check the host firewall rules:
   ```bash
   sudo iptables -S | grep -- '--dport <port>'
   sudo nft list ruleset | grep <port>
   sudo firewall-cmd --list-all 2>/dev/null
   ```
4. Check the cloud security group inbound rules:
   ```bash
   aws ec2 describe-security-groups --group-ids <sg-id> --query 'SecurityGroups[0].IpPermissions[?FromPort==`<port>`]'
   ```

## Remediation
- **Host firewall drops the port:** add an allow rule, then persist it:
  ```bash
  sudo firewall-cmd --permanent --add-port=<port>/tcp && sudo firewall-cmd --reload
  ```
- **Security group missing the rule:** add an ingress rule for the client's CIDR or security group only:
  ```bash
  aws ec2 authorize-security-group-ingress --group-id <sg-id> --protocol tcp --port <port> --cidr <client-cidr>
  ```
- **Service bound to localhost only:** change its bind address in the configuration, then restart the service.

**Verify:**
```bash
nc -zv -w 5 <host> <port>
```
The connection should succeed.

## Rollback
Remove the rule you added once the incident is closed:
```bash
aws ec2 revoke-security-group-ingress --group-id <sg-id> --protocol tcp --port <port> --cidr <client-cidr>
```
Restore the previous firewall configuration from version control if the change caused other problems.

## Escalation
- **Owner:** the team that changed the firewall or security group
- **Page when:** a production service is unreachable by clients
- **Escalate to the security team** for any rule opened to a broad CIDR range
