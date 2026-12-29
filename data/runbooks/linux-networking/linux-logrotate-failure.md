# Log Rotation Failure Filling Disk

## Overview
Log rotation has stopped working, so logs grow until the disk fills. The rotation config may be invalid, the cron or timer may not run, or the service may not reopen its log file after rotation.

**Severity:** SEV2 if the disk is above 85%, SEV3 otherwise
**Service:** logrotate and the services writing logs

## Symptoms
- A log file is many gigabytes and not rotated
- No new rotated files (for example `.1`, `.gz`) in the log directory
- logrotate errors in the system journal

## Prerequisites
- SSH or SSM access with `sudo`

## Diagnosis
1. Check the last logrotate run and any errors:
   ```bash
   sudo journalctl -u logrotate.service --since "7 days ago" --no-pager | tail -30
   ```
2. Test the configuration for the affected log in debug mode:
   ```bash
   sudo logrotate -d /etc/logrotate.d/<app>
   ```
3. Confirm the timer is active:
   ```bash
   systemctl list-timers | grep -i logrotate
   ```
4. Check whether the service holds the file open after rotation:
   ```bash
   sudo lsof +L1 | grep '/var/log'
   ```

## Remediation
- **Invalid configuration:** fix the syntax in `/etc/logrotate.d/<app>`, then rerun it:
  ```bash
  sudo logrotate -f /etc/logrotate.d/<app>
  ```
- **Timer disabled:** enable it:
  ```bash
  sudo systemctl enable --now logrotate.timer
  ```
- **Service keeps writing to the old file:** add a `postrotate` step that signals the service to reopen its logs (for example `systemctl kill -s USR1 <service>`), then rotate again.
- **Immediate space relief:** truncate the oversized log, as described in the disk-full runbook.

**Verify:**
```bash
sudo logrotate -d /etc/logrotate.d/<app> 2>&1 | tail -5
df -h /var
```
Debug output should show no errors, and disk usage should be falling.

## Rollback
Restore the previous logrotate configuration from version control if the new rule removes logs you need.

## Escalation
- **Owner:** owning application team for the service's logs, platform team for logrotate
- **Page when:** a log file threatens to fill a production disk
- **Escalate to the security team** if logs needed for audit were removed
