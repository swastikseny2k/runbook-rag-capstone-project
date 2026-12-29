# Linux Zombie Processes Accumulating

## Overview
Child processes have exited but their parent has not collected their exit status. Zombies use almost no memory, but they occupy process table slots. If the table fills, no new processes can start.

**Severity:** SEV3, SEV2 if new processes cannot start
**Service:** Any Linux host running a process-spawning service

## Symptoms
- `ps` shows many processes in `Z` (zombie) state
- Errors: `fork: retry: Resource temporarily unavailable`
- Jobs fail to start on the host

## Prerequisites
- SSH or SSM access with `sudo`

## Diagnosis
1. Count zombies and find their parents:
   ```bash
   ps -eo stat,pid,ppid,comm | awk '$1 ~ /Z/' | head -30
   ```
2. Identify the parent process that is not reaping children:
   ```bash
   ps -o pid,comm,ppid -p $(ps -eo stat,ppid | awk '$1 ~ /Z/ {print $2}' | sort -u | tr '\n' ',' | sed 's/,$//')
   ```
3. Check the process table limit:
   ```bash
   cat /proc/sys/kernel/pid_max
   ps -eLf | wc -l
   ```

## Remediation
- **Parent is a buggy service:** restart the parent. Its zombies are reparented to init and cleaned up.
  ```bash
  sudo systemctl restart <service-name>
  ```
- **Parent is a shell or script:** fix the script to wait for its children, or use an init process such as `tini` in containers.
- **Process table nearly full:** raise the limit temporarily:
  ```bash
  sudo sysctl -w kernel.pid_max=4194304
  ```

**Verify:**
```bash
ps -eo stat | grep -c '^Z'
```
The count should be zero or close to it.

## Rollback
Restore the previous `pid_max` value if you changed it:
```bash
sudo sysctl -w kernel.pid_max=<previous-value>
```

## Escalation
- **Owner:** owning application team for the parent service
- **Page when:** new processes cannot start on a production host
- **Escalate to the platform team** if the buggy parent is part of a base image
