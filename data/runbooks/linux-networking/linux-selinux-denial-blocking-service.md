# SELinux Denial Blocking a Service

## Overview
SELinux is blocking a service from accessing a file, port, or network resource. The service fails with permission errors even though file mode bits look correct.

**Severity:** SEV2 for production, SEV3 otherwise
**Service:** Hosts with SELinux in enforcing mode (RHEL, Rocky, Fedora)

## Symptoms
- Permission denied errors on files that Unix permissions allow
- `Permission denied` on binding a non-standard port
- Audit log shows `avc: denied`

## Prerequisites
- SSH or SSM access with `sudo`

## Diagnosis
1. Confirm SELinux is enforcing:
   ```bash
   getenforce
   ```
2. Find recent denials:
   ```bash
   sudo ausearch -m avc -ts recent | tail -20
   ```
3. Explain the denial in plain language:
   ```bash
   sudo ausearch -m avc -ts recent | audit2why | head -30
   ```
4. Check the file context of the affected path:
   ```bash
   ls -Z <path>
   ```

## Remediation
- **Wrong file context:** restore the default label:
  ```bash
  sudo restorecon -Rv <path>
  ```
- **Non-standard port:** allow the service to bind it:
  ```bash
  sudo semanage port -a -t http_port_t -p tcp <port>
  ```
- **Custom policy needed:** generate a module from the denials, and review it before loading. Do not switch to permissive mode for production:
  ```bash
  sudo ausearch -m avc -ts recent | audit2allow -M <module-name>
  sudo semodule -i <module-name>.pp
  ```

**Verify:**
```bash
sudo ausearch -m avc -ts recent | tail -3
sudo systemctl restart <service-name> && sudo systemctl is-active <service-name>
```
No new denials should appear, and the service should be active.

## Rollback
Remove a custom policy module if it is too broad:
```bash
sudo semodule -r <module-name>
```
Remove a port label if it was added in error:
```bash
sudo semanage port -d -t http_port_t -p tcp <port>
```

## Escalation
- **Owner:** platform team
- **Page when:** a production service is blocked by SELinux
- **Escalate to the security team** before loading any custom policy module, since it changes host security
