# systemd Service Failed to Start

## Overview
A systemd unit failed to start, or keeps restarting and reaching its start limit. The service stays down until the cause is fixed.

**Severity:** SEV2 for production services, SEV3 otherwise
**Service:** Any service managed by systemd

## Symptoms
- `systemctl status` shows `failed` or `start-limit-hit`
- Log entries: `Start request repeated too quickly` or the application's own startup error
- Service unreachable, with its port not listening

## Prerequisites
- SSH or SSM access with `sudo`

## Diagnosis
1. Check the unit's status and last log lines:
   ```bash
   sudo systemctl status <service-name> --no-pager -l
   ```
2. Read the full journal for the unit since the last successful start:
   ```bash
   sudo journalctl -u <service-name> --since "1 hour ago" --no-pager | tail -100
   ```
3. Check the unit file and whether the executable and config paths exist:
   ```bash
   sudo systemctl cat <service-name>
   ```
4. Validate the configuration with the service's own check tool, if it has one:
   ```bash
   sudo <service-binary> --config-test
   ```
5. Check for environment or permission problems:
   ```bash
   sudo -u <service-user> test -r <config-file> && echo readable
   ```

## Remediation
- **Missing environment file or secret:** restore it from the source of truth, then restart.
- **Bad configuration:** correct the setting, validate it, then start:
  ```bash
  sudo systemctl reset-failed <service-name>
  sudo systemctl start <service-name>
  ```
- **Port in use by another process:** find it and stop the conflicting process after confirming it should not be running:
  ```bash
  sudo ss -tlnp | grep ':<port>'
  ```
- **Dependency not ready:** check the `After=` and `Requires=` lines in the unit and fix the dependency.

**Verify:**
```bash
sudo systemctl is-active <service-name>
curl -sf localhost:<port>/healthz && echo healthy
```

## Rollback
Restore the previous unit file or configuration from version control, then reload:
```bash
sudo systemctl daemon-reload && sudo systemctl restart <service-name>
```

## Escalation
- **Owner:** owning application team
- **Page when:** a production service has been down for more than 5 minutes
- **Escalate to the platform team** if the failure is in the host base image or configuration management
