# Linux Inode Exhaustion

## Overview
A filesystem has run out of inodes, the index entries that track files. Writes fail even though `df -h` shows free space, because the filesystem cannot create new files.

**Severity:** SEV2
**Service:** Host filesystem, often on volumes holding many small files (session stores, caches, mail spools, build artifacts)

## Symptoms
- Errors: `No space left on device` while `df -h` shows space free
- `df -i` shows 100% inode use
- Applications fail to create temporary or session files

## Prerequisites
- SSH or SSM access with `sudo`

## Diagnosis
1. Confirm inode usage:
   ```bash
   df -i
   ```
2. Find the directories with the most files (replace `/var` with the affected mount):
   ```bash
   sudo find /var -xdev -printf '%h\n' 2>/dev/null | sort | uniq -c | sort -rn | head -15
   ```
3. Look for a directory of many small files, such as sessions or temp files:
   ```bash
   sudo ls -f /var/lib/<app>/sessions | head -5
   sudo find /var/lib/<app>/sessions -type f | wc -l
   ```

## Remediation
- **Stale session or temp files:** remove files older than the retention period:
  ```bash
  sudo find /var/lib/<app>/sessions -type f -mtime +1 -delete
  ```
- **Build or package caches:** clear them with the owning tool's cache command, or delete old directories.
- **Long-term:** create the filesystem with more inodes, or move the directory to a volume sized for it. Inode counts cannot be changed on an existing ext4 filesystem without reformatting.
  ```bash
  sudo tune2fs -l /dev/<device> | grep -i 'inode count'
  ```
- **Fix the source:** change the application to clean up its files, or store them in a database or object store.

**Verify:**
```bash
df -i <mount-point>
```
Inode use should drop below 80%.

## Rollback
Deleted session files log users out, so schedule deletion for low-traffic periods when possible. Files deleted from caches are regenerated, but confirm that before removing anything from a data directory.

## Escalation
- **Owner:** owning application team
- **Page when:** a production service cannot create files
- **Escalate to the platform team** for filesystem recreation or a volume change
