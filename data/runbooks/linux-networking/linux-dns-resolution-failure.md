# Linux DNS Resolution Failure

## Overview
A host cannot resolve hostnames, so connections to services by name fail. The network may still work by IP address.

**Severity:** SEV2, SEV1 if it affects many services
**Service:** Host resolver configuration and upstream DNS servers

## Symptoms
- `curl` or application logs show `Could not resolve host` or `Temporary failure in name resolution`
- Connections by IP address still succeed
- `dig` or `nslookup` times out or returns `SERVFAIL`

## Prerequisites
- SSH or SSM access with `sudo`
- Knowledge of the expected DNS servers for the environment

## Diagnosis
1. Check which resolver the host uses:
   ```bash
   cat /etc/resolv.conf
   resolvectl status 2>/dev/null | head -30
   ```
2. Query the resolver directly, then a public name:
   ```bash
   dig @<resolver-ip> <internal-hostname> +short
   dig @<resolver-ip> example.com +short +time=2
   ```
3. Check whether the resolver is reachable on port 53:
   ```bash
   nc -zvu <resolver-ip> 53
   ```
4. Check the name service switch order and local hosts file:
   ```bash
   grep hosts /etc/nsswitch.conf
   ```
5. Check that the resolver service is healthy, if the host runs one:
   ```bash
   sudo systemctl status systemd-resolved --no-pager
   ```

## Remediation
- **Resolver unreachable:** check the route and security group or firewall rule to the resolver, then fix it.
- **Resolver overwrote `/etc/resolv.conf`:** restore the managed configuration:
  ```bash
  sudo systemctl restart systemd-resolved
  ```
- **Upstream DNS service failing:** fail over to the secondary resolver in the VPC DHCP options or host configuration.
- **Stale cache:** flush it:
  ```bash
  sudo resolvectl flush-caches
  ```

**Verify:**
```bash
getent hosts <internal-hostname>
curl -sI https://<service-hostname> | head -1
```
The hostname should resolve to the expected address, and the service should respond.

## Rollback
Restore the previous resolver configuration from version control or the configuration management tool. Remove any hosts-file entry you added temporarily.

## Escalation
- **Owner:** network team (DNS infrastructure), platform team for host configuration
- **Page when:** name resolution fails for more than one service in production
- **Escalate to the DNS provider** if the upstream service itself is down
