# Docker Build Cache Filling the CI Runner Disk

## Overview
Docker build cache and dangling images have grown until the CI runner disk is full. Builds fail with disk errors, and other jobs on the same runner stop too.

**Severity:** SEV3 for a single runner, SEV2 if production builds are blocked
**Service:** CI build runners using Docker

## Symptoms
- Build fails with `no space left on device` during `docker build` or `docker buildx`
- `df -h` shows the Docker data directory near 100%
- Builds get slower as the cache grows

## Prerequisites
- SSH or SSM access to the runner with `sudo`

## Diagnosis
1. Check disk use and Docker's own usage summary:
   ```bash
   df -h /var/lib/docker
   sudo docker system df
   ```
2. Count dangling images and build cache entries:
   ```bash
   sudo docker images -f dangling=true -q | wc -l
   sudo docker buildx du 2>/dev/null | tail -3
   ```
3. Check for stopped containers left behind by jobs:
   ```bash
   sudo docker ps -a --filter status=exited -q | wc -l
   ```

## Remediation
- **Clear unused containers, images, and build cache older than 48 hours:**
  ```bash
  sudo docker container prune -f
  sudo docker image prune -af --filter "until=48h"
  sudo docker builder prune -af --filter "until=48h"
  ```
- **Still full:** remove unused volumes, after confirming no job needs them:
  ```bash
  sudo docker volume prune -f
  ```
- **Prevent recurrence:** schedule the same prune nightly, using a cron job or systemd timer, and set a build cache size limit in the buildx configuration.
- **Recurring growth from one repository:** pin base images to specific versions, so the cache is reused more effectively.

**Verify:**
```bash
df -h /var/lib/docker
sudo docker system df
```
Disk use should fall below 70%.

## Rollback
Pruned cache is rebuilt on the next run, so this step is safe. Restore a removed volume only from backup if a job depended on its data. Confirm no job is running before pruning.

## Escalation
- **Owner:** platform or developer productivity team
- **Page when:** production builds are blocked
- **Escalate to the owning team** when one repository is consistently filling the cache
