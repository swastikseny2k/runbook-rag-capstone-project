# Linux File Descriptor Exhaustion

## Overview
A process has reached its open file limit, so it cannot open new sockets or files. Errors appear as `Too many open files`.

**Severity:** SEV2
**Service:** Any Linux process that holds many sockets or files open

## Symptoms
- Logs show `Too many open files` (`EMFILE`) or `accept4: too many open files`
- New connections are refused while existing ones keep working
- The process's open file count is at its limit

## Prerequisites
- SSH or SSM access with `sudo`

## Diagnosis
1. Find the process ID and its limit:
   ```bash
   pgrep -a <process-name>
   sudo cat /proc/<pid>/limits | grep -i 'open files'
   ```
2. Count open descriptors:
   ```bash
   sudo ls /proc/<pid>/fd | wc -l
   ```
3. See what kinds of descriptors are open:
   ```bash
   sudo lsof -p <pid> | awk '{print $5}' | sort | uniq -c | sort -rn | head
   ```
4. Check the system-wide limit and usage:
   ```bash
   cat /proc/sys/fs/file-nr
   ```

## Remediation
- **Limit too low for the workload:** raise the limit for the service in its systemd unit:
  ```bash
  sudo systemctl edit <service-name>
  ```
  Add:
  ```ini
  [Service]
  LimitNOFILE=65536
  ```
  Then reload and restart:
  ```bash
  sudo systemctl daemon-reload && sudo systemctl restart <service-name>
  ```
- **File descriptor leak:** restart the process as a short-term fix, and fix the leak in the code.
- **Many idle connections:** tune the keep-alive or idle timeout in the application.

**Verify:**
```bash
sudo ls /proc/<pid>/fd | wc -l
sudo cat /proc/<pid>/limits | grep 'open files'
```
The new limit should show, and the open count should stay well below it.

## Rollback
Remove the `LimitNOFILE` drop-in and restart the service:
```bash
sudo rm /etc/systemd/system/<service-name>.service.d/override.conf
sudo systemctl daemon-reload && sudo systemctl restart <service-name>
```

## Escalation
- **Owner:** owning application team
- **Page when:** a production service refuses connections because of descriptor exhaustion
- **Escalate to the platform team** if the system-wide limit is reached
