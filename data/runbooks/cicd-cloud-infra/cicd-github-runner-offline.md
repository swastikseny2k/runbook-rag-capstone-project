# GitHub Actions Self-Hosted Runner Offline

## Overview
A self-hosted GitHub Actions runner has disconnected, so jobs that target its labels queue indefinitely. Deployments and tests that depend on it stop.

**Severity:** SEV2 if production deployments are blocked, SEV3 otherwise
**Service:** CI/CD (GitHub Actions self-hosted runners)

## Symptoms
- Jobs stay in `Queued` with the message `Waiting for a runner to pick up this job`
- Runner shows `Offline` in the repository or organization runner settings
- Runner host logs show `Failed to connect` or `Runner listener exited with error code`

## Prerequisites
- SSH or SSM access to the runner host with `sudo`
- Admin access to the GitHub organization or repository runners page

## Diagnosis
1. Check the runner service on the host:
   ```bash
   sudo systemctl status actions.runner.*.service --no-pager
   ```
2. Read the runner's own log:
   ```bash
   sudo journalctl -u 'actions.runner.*' --since "2 hours ago" --no-pager | tail -100
   ```
3. Check outbound connectivity to GitHub:
   ```bash
   curl -sI https://api.github.com | head -1
   curl -sI https://pipelines.actions.githubusercontent.com | head -1
   ```
4. Check disk space and memory, since a full disk often stops the runner:
   ```bash
   df -h /
   free -m
   ```
5. Check for an expired runner registration token or a removed runner entry in the GitHub UI.

## Remediation
- **Service stopped:** restart it:
  ```bash
  sudo systemctl restart actions.runner.<org>-<repo>.<runner-name>.service
  ```
- **Disk full:** clean the work directory and Docker artifacts, then restart the runner (see the Docker build cache runbook).
- **Runner removed from GitHub:** create a new registration token in the UI, then reconfigure:
  ```bash
  cd ~/actions-runner && ./config.sh remove --token <removal-token>
  ./config.sh --url https://github.com/<org> --token <registration-token> --labels <labels> --unattended
  sudo ./svc.sh install && sudo ./svc.sh start
  ```
- **Network blocked:** check the egress firewall or proxy rules for GitHub endpoints.

**Verify:**
```bash
sudo systemctl is-active actions.runner.*.service
```
The runner should show `Idle` in the GitHub UI, and queued jobs should start.

## Rollback
If the new registration causes problems, remove the runner and restore the previous runner configuration from the host backup. Do not remove the runner while a production job is running.

## Escalation
- **Owner:** the platform or developer productivity team
- **Page when:** a production deploy job is queued for more than 15 minutes
- **Escalate to the security team** if a runner was removed or re-registered without a change record
