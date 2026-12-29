# Linux OOM Killer Terminating Processes

## Overview
The kernel is out of memory and has killed a process to free RAM. The killed process may be a critical service, so the failure looks like a random crash.

**Severity:** SEV2 for a critical service, SEV3 for a batch job
**Service:** Linux host memory

## Symptoms
- A service stops without an application error
- Kernel log shows `Out of memory: Killed process <pid> (<name>)`
- Memory use on the host is at or near the limit

## Prerequisites
- SSH or SSM access with `sudo`

## Diagnosis
1. Confirm the OOM event and the killed process:
   ```bash
   sudo dmesg -T | grep -i 'killed process' | tail -10
   ```
2. Check the memory state at the time of the event, if the monitoring agent keeps history:
   ```bash
   free -m
   ```
3. Find the processes using the most memory now:
   ```bash
   ps -eo pid,comm,rss,%mem --sort=-rss | head -15
   ```
4. Check each service's configured memory limit, if it is under systemd:
   ```bash
   systemctl show <service-name> -p MemoryMax -p MemoryHigh
   ```

## Remediation
- **Service restarted but host is still tight:** restart the service, then confirm its usage is stable:
  ```bash
  sudo systemctl restart <service-name>
  ```
- **Set a memory limit so one service cannot starve others:**
  ```bash
  sudo systemctl set-property <service-name> MemoryMax=2G
  ```
- **Host too small for its workload:** move a service off the host, or resize it.
- **Memory leak:** raise it with the owning team, and monitor restarts.

**Verify:**
```bash
free -m
sudo dmesg -T | tail -5
```
Available memory should be healthy, and no new OOM events should appear.

## Rollback
Remove the memory limit if it causes the service to fail under normal load:
```bash
sudo systemctl set-property <service-name> MemoryMax=infinity
```

## Escalation
- **Owner:** owning application team
- **Page when:** a critical service was killed by the OOM killer
- **Escalate to the platform team** when the host needs resizing or workloads should move
