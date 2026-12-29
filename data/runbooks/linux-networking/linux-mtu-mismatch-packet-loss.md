# MTU Mismatch Causing Large Packet Loss

## Overview
Small requests succeed, but large transfers hang or fail. This usually means a path between hosts (often a VPN, tunnel, or overlay network) has a smaller MTU than the endpoints assume, and packets that need fragmentation are dropped.

**Severity:** SEV2
**Service:** Network paths using tunnels, VPNs, or overlay networks

## Symptoms
- `ping` works, but `ping -s 1472` or larger fails
- HTTPS handshakes or large API responses hang
- Connections stall after the first few packets

## Prerequisites
- Shell access to both endpoints with `sudo`

## Diagnosis
1. Find the path MTU by testing with the don't-fragment flag:
   ```bash
   ping -M do -s 1472 -c 3 <remote-host>
   ping -M do -s 1400 -c 3 <remote-host>
   ```
   Decrease the size until replies return. The largest working size plus 28 is the path MTU.
2. Check the interface MTU:
   ```bash
   ip link show | grep mtu
   ```
3. Check the tunnel or overlay interface MTU (for example WireGuard or VXLAN):
   ```bash
   ip link show <tunnel-interface> | grep mtu
   ```

## Remediation
- **Tunnel MTU too high:** lower the interface MTU to match the path:
  ```bash
  sudo ip link set dev <tunnel-interface> mtu 1400
  ```
- **Persist the change** in the network configuration (netplan, NetworkManager, or the tunnel's own config).
- **Clamp TCP MSS on a gateway** so clients negotiate smaller segments:
  ```bash
  sudo iptables -t mangle -A FORWARD -p tcp --tcp-flags SYN,RST SYN -j TCPMSS --clamp-mss-to-pmtu
  ```

**Verify:**
```bash
ping -M do -s 1372 -c 3 <remote-host>
```
A ping at the reduced size should succeed, and the stalled transfers should complete.

## Rollback
Restore the original MTU:
```bash
sudo ip link set dev <tunnel-interface> mtu <previous-value>
```
Remove the iptables rule if it causes problems:
```bash
sudo iptables -t mangle -D FORWARD -p tcp --tcp-flags SYN,RST SYN -j TCPMSS --clamp-mss-to-pmtu
```

## Escalation
- **Owner:** network team
- **Page when:** production traffic over a tunnel or overlay is failing for large transfers
- **Escalate to the VPN or overlay owner** if the tunnel configuration changed
