# Linux High Load Average

## Overview
The load average is far above the CPU count. Processes are either running or waiting for CPU or I/O, so the host responds slowly. Load can rise from CPU, disk wait, or both.

**Severity:** SEV2 when latency is affected, SEV3 otherwise
**Service:** Linux host

## Symptoms
- `uptime` shows a 1-minute load several times the number of CPUs
- Commands and SSH sessions respond slowly
- High `%wa` (I/O wait) or high `%us`/`%sy` (CPU) in `top`

## Prerequisites
- SSH or SSM access with `sudo`

## Diagnosis
1. Check load against CPU count:
   ```bash
   uptime
   nproc
   ```
2. Determine whether CPU or I/O is the bottleneck:
   ```bash
   vmstat 1 5
   ```
   A high `b` (blocked) column and high `wa` point to I/O. High `us` or `sy` points to CPU.
3. Find the top CPU and memory consumers:
   ```bash
   top -b -n1 | head -20
   ```
4. Find processes stuck in uninterruptible sleep (`D` state), which add to load without using CPU:
   ```bash
   ps -eo state,pid,comm | awk '$1 ~ /D/'
   ```
5. Check disk latency:
   ```bash
   iostat -x 1 5
   ```

## Remediation
- **CPU-bound process:** restart it if it is safe, or lower its priority:
  ```bash
  sudo renice +10 -p <pid>
  ```
- **I/O-bound (high `wa`):** find the heavy writer with `iotop`, then pause or throttle the job:
  ```bash
  sudo iotop -oPa | head -20
  ```
- **Runaway service:** restart the service through systemd:
  ```bash
  sudo systemctl restart <service-name>
  ```
- **Sustained demand:** add capacity (larger instance or another node behind the load balancer).

**Verify:**
```bash
uptime
```
The 1-minute load should fall below the CPU count.

## Rollback
If you reniced or restarted a process that was doing necessary work, restore its priority or let the job rerun from its last checkpoint. Confirm the restarted service is healthy.

## Escalation
- **Owner:** owning application team
- **Page when:** load stays above 2× CPU count for more than 10 minutes on a production host
- **Escalate to the platform team** when the cause is the host or storage rather than the application
