# Root Filesystem Mounted Read-Only

## Overview
The filesystem was remounted read-only, usually because the kernel detected errors on the disk. Every write fails, and services stop. Continuing to use the volume can cause more damage.

**Severity:** SEV1
**Service:** Host root or data filesystem

## Symptoms
- Errors: `Read-only file system` on writes
- Services fail after writing logs or state
- `mount` shows the filesystem with `ro`

## Prerequisites
- Console or SSM access, since SSH may fail on a read-only root
- Approval from the incident commander before any reboot or disk operation

## Diagnosis
1. Confirm the filesystem is read-only:
   ```bash
   mount | grep ' / '
   grep ' ro,' /proc/mounts
   ```
2. Look for disk errors in the kernel log:
   ```bash
   sudo dmesg -T | grep -Ei 'ext4|xfs|I/O error|remount' | tail -30
   ```
3. Check disk health:
   ```bash
   sudo smartctl -H /dev/<device>
   ```
4. Check whether the cloud volume reports an issue in the console or monitoring.

## Remediation
- **Transient error:** do not remount in place without checking the filesystem first. Plan a reboot with the owner's approval, then run a filesystem check on the next boot.
- **Filesystem check (requires unmounted volume):**
  ```bash
  sudo umount /dev/<device>
  sudo fsck -y /dev/<device>
  ```
- **Hardware or cloud volume failure:** stop the workload, snapshot the volume, and attach a new volume restored from the snapshot.
- **Remount as read-write only after the check passes:**
  ```bash
  sudo mount -o remount,rw /
  ```

**Verify:**
```bash
touch /tmp/rw-test && rm /tmp/rw-test && echo writable
grep ' / ' /proc/mounts
```
The filesystem should be writable, and no new I/O errors should appear in the kernel log.

## Rollback
If the volume was replaced, keep the original volume attached but detached from the instance until the incident is closed. Do not delete it.

## Escalation
- **Owner:** platform team, with the incident commander
- **Page immediately:** this is always SEV1 for a production host
- **Escalate to the cloud provider** if the volume reports hardware errors
