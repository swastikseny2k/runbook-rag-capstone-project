# Linux Memory Pressure and Swap Thrashing

## Overview
The host has exhausted physical memory and is swapping heavily. Constant swap in and out makes the system extremely slow, and the OOM killer may start terminating processes.

**Severity:** SEV2, SEV1 if the OOM killer is terminating production services
**Service:** Linux host

## Symptoms
- High swap usage with high `si`/`so` values in `vmstat`
- Very slow command responses and SSH sessions
- Kernel logs show `Out of memory: Killed process`

## Prerequisites
- SSH or SSM access with `sudo`

## Diagnosis
1. Check memory and swap:
   ```bash
   free -m
   swapon --show
   ```
2. Measure swap activity (`si` and `so` columns should be near zero):
   ```bash
   vmstat 1 5
   ```
3. Find the largest memory consumers:
   ```bash
   ps -eo pid,comm,rss --sort=-rss | head -15
   ```
4. Check recent OOM kills:
   ```bash
   sudo dmesg -T | grep -i 'killed process' | tail -10
   ```

## Remediation
- **Single runaway process:** restart its service:
  ```bash
  sudo systemctl restart <service-name>
  ```
- **Memory leak in a service:** restart it, then schedule a fix and monitor the growth.
- **Workload too large for the host:** move a service to another host, or resize the instance.
- **Emergency relief:** add temporary swap space, if the disk has room:
  ```bash
  sudo fallocate -l 4G /swapfile2 && sudo chmod 600 /swapfile2 && sudo mkswap /swapfile2 && sudo swapon /swapfile2
  ```

**Verify:**
```bash
free -m
vmstat 1 5
```
Swap use should fall, and the `si`/`so` columns should stay near zero.

## Rollback
Remove temporary swap after the incident:
```bash
sudo swapoff /swapfile2 && sudo rm /swapfile2
```

## Escalation
- **Owner:** owning application team
- **Page when:** the OOM killer has terminated a production process
- **Escalate to the platform team** when the host needs a resize or a workload should move
