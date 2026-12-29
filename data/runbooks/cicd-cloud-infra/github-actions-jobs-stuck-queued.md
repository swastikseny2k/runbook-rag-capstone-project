# GitHub Actions Jobs Stuck in Queued

## Overview
Workflow jobs stay in `Queued` and never start. The cause may be a concurrency limit, a runner group restriction, a GitHub service incident, or a workflow that requests labels no runner has.

**Severity:** SEV3, SEV2 if release pipelines are blocked
**Service:** GitHub Actions

## Symptoms
- Jobs show `Queued` for many minutes with no runner assigned
- Only some workflows are affected
- Concurrency group shows pending runs waiting on a running job

## Prerequisites
- `gh` CLI authenticated with read access to the repository
- Admin access to the runner group settings, if self-hosted runners are used

## Diagnosis
1. List queued and in-progress runs:
   ```bash
   gh run list --repo <org>/<repo> --status queued --limit 20
   gh run list --repo <org>/<repo> --status in_progress --limit 20
   ```
2. Check the jobs of a stuck run, including the labels they require:
   ```bash
   gh run view <run-id> --repo <org>/<repo> --json jobs --jq '.jobs[] | {name, status, labels: .labels}'
   ```
3. Check whether a concurrency group is blocking the run:
   ```bash
   grep -n 'concurrency' .github/workflows/*.yml
   ```
4. Check the GitHub status page for an incident:
   ```bash
   curl -s https://www.githubstatus.com/api/v2/status.json | python3 -c 'import sys,json;print(json.load(sys.stdin)["status"]["description"])'
   ```

## Remediation
- **Concurrency group holding a job:** cancel the older run if it is superseded:
  ```bash
  gh run cancel <older-run-id> --repo <org>/<repo>
  ```
- **Required label not on any runner:** correct the `runs-on` labels, or bring a matching runner online (see the runner-offline runbook).
- **Self-hosted runner quota reached:** scale the runner pool or cancel low-priority runs.
- **GitHub incident:** wait for resolution. Do not re-run repeatedly, since that adds to the queue.

**Verify:**
```bash
gh run list --repo <org>/<repo> --status queued --limit 5
```
Queued runs should start within a few minutes.

## Rollback
If you cancelled a run that was needed, re-run it:
```bash
gh run rerun <run-id> --repo <org>/<repo>
```

## Escalation
- **Owner:** the repository owner, with the platform team for shared runners
- **Page when:** a release pipeline has been queued for more than 15 minutes
- **Escalate to GitHub support** if the status page shows no incident but jobs are not starting
