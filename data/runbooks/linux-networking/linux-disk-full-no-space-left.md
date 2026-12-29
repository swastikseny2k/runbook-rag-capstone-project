# Linux Disk Full: "No Space Left on Device"

## Overview
A filesystem has no free blocks, so writes fail. Services that log or write temporary files stop working, and databases may stop accepting writes.

**Severity:** SEV1 for a root or database volume, SEV2 for application volumes
**Service:** Host filesystem (any Linux server)

## Symptoms
- Application or system errors: `write error: No space left on device` (`ENOSPC`)
- `df -h` shows a filesystem at 100% use
- Services fail to start or log writes fail

## Prerequisites
- SSH or SSM access to the host with `sudo`
- Knowledge of which volume the application uses

## Diagnosis
1. Confirm which filesystem is full:
   ```bash
   df -h
   ```
2. Find the largest directories on that filesystem (replace `/var` with the full mount point):
   ```bash
   sudo du -xh /var --max-depth=2 2>/dev/null | sort -rh | head -20
   ```
3. Find the largest individual files:
   ```bash
   sudo find /var -xdev -type f -size +500M -exec ls -lh {} \; 2>/dev/null | head -20
   ```
4. Check for deleted files that a process still holds open. Their space is not released until the process exits:
   ```bash
   sudo lsof +L1 | head -20
   ```

## Remediation
- **Old logs filling the disk:** compress or remove rotated logs older than the retention period:
  ```bash
  sudo find /var/log -name '*.gz' -mtime +14 -delete
  ```
- **Deleted file still held by a process:** restart the owning service so the space is released:
  ```bash
  sudo systemctl restart <service-name>
  ```
- **Truncate a runaway log without deleting it** (keeps the file handle valid):
  ```bash
  sudo truncate -s 0 /var/log/<app>/<runaway>.log
  ```
- **Long-term:** expand the volume, or move the data directory to a larger disk.

**Verify:**
```bash
df -h <mount-point>
```
Usage should be below 80%, and the affected service should be writing normally.

## Rollback
Log data cannot be recovered after deletion. If you removed logs needed for audit, restore them from the log archive. Restart services only after confirming they start cleanly with the new free space.

## Escalation
- **Owner:** the owning application team for application volumes, the platform team for system volumes
- **Page when:** a production database or core service cannot write
- **Escalate to the cloud or infrastructure team** if the volume must be expanded urgently
