# Linux Ephemeral Port Exhaustion

## Overview
A host has used up its ephemeral (outbound) ports, so new outgoing connections fail. Common in services that open a new connection per request to a single destination without reusing connections.

**Severity:** SEV2
**Service:** Client-side services making many outbound connections (proxies, API clients, load generators)

## Symptoms
- Errors: `Cannot assign requested address` (`EADDRNOTAVAIL`)
- Many sockets in `TIME_WAIT` state
- Outbound requests fail intermittently under load, while inbound traffic is fine

## Prerequisites
- SSH or SSM access with `sudo`

## Diagnosis
1. Count sockets by state:
   ```bash
   ss -tan | awk 'NR>1 {print $1}' | sort | uniq -c
   ```
2. Check the ephemeral port range:
   ```bash
   sysctl net.ipv4.ip_local_port_range
   ```
3. Find which destination is consuming the most ports:
   ```bash
   ss -tan state time-wait | awk 'NR>1 {print $5}' | sort | uniq -c | sort -rn | head -10
   ```

## Remediation
- **Client not reusing connections:** enable keep-alive or connection pooling in the application, then restart the service.
- **Short-term relief:** widen the ephemeral port range and allow reuse of `TIME_WAIT` sockets for outbound connections:
  ```bash
  sudo sysctl -w net.ipv4.ip_local_port_range="10240 65535"
  sudo sysctl -w net.ipv4.tcp_tw_reuse=1
  ```
- **Persist the setting** by adding it to `/etc/sysctl.d/99-ephemeral.conf` after the incident.

**Verify:**
```bash
ss -tan | awk 'NR>1 {print $1}' | sort | uniq -c
```
`TIME_WAIT` should fall, and outbound requests should succeed under the same load.

## Rollback
Revert the sysctl settings:
```bash
sudo sysctl -w net.ipv4.tcp_tw_reuse=0
sudo sysctl -w net.ipv4.ip_local_port_range="32768 60999"
```

## Escalation
- **Owner:** owning application team
- **Page when:** outbound calls fail for a production service for more than 5 minutes
- **Escalate to the platform team** if the issue affects many hosts at once
