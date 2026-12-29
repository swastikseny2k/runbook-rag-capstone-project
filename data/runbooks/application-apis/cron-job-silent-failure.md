# Scheduled Cron Job Failing Silently

## Overview
A scheduled job has stopped running, or runs and exits without doing its work, and nothing alerts. The job's output is missing, and downstream consumers see stale data.

**Severity:** SEV3 by default, SEV2 for billing, reporting to customers, or compliance jobs
**Service:** Scheduled jobs (Kubernetes CronJobs, systemd timers, or cloud schedulers)

## Symptoms
- The expected output is missing or old
- The job's last successful run is older than its schedule
- The job shows success, but processed zero records

## Prerequisites
- `kubectl` access to the namespace, or SSH access to the host running the timer
- Access to the job's logs and expected output

## Diagnosis
1. Check the CronJob's last schedule and recent job status:
   ```bash
   kubectl -n <namespace> get cronjob <cronjob-name>
   kubectl -n <namespace> get jobs -l job-name --sort-by=.metadata.creationTimestamp | tail -5
   ```
2. Check the logs of the most recent run:
   ```bash
   kubectl -n <namespace> logs job/<latest-job-name> --tail=100
   ```
3. Check whether the schedule is suspended or the concurrency policy is blocking new runs:
   ```bash
   kubectl -n <namespace> get cronjob <cronjob-name> -o jsonpath='{.spec.suspend} {.spec.concurrencyPolicy}{"\n"}'
   ```
4. For a systemd timer on a host:
   ```bash
   systemctl list-timers | grep <job-name>
   sudo journalctl -u <job-name>.service --since "2 days ago" --no-pager | tail -50
   ```
5. Confirm the job reports zero items processed, if its logs include a count.

## Remediation
- **Suspended or missed schedule:** resume it:
  ```bash
  kubectl -n <namespace> patch cronjob <cronjob-name> -p '{"spec":{"suspend":false}}'
  ```
- **Concurrency policy blocking runs:** a stuck previous run holds the slot. Delete the stuck job after checking it is not doing work.
- **Job exits 0 with no work:** fix the input query or the environment variable it depends on.
- **Run it once manually** to backfill the missed window:
  ```bash
  kubectl -n <namespace> create job --from=cronjob/<cronjob-name> <cronjob-name>-manual-$(date +%s)
  ```
- **Add an alert** on the job's last successful run time, so the failure is detected next time.

**Verify:**
```bash
kubectl -n <namespace> get jobs -l job-name --sort-by=.metadata.creationTimestamp | tail -2
```
The latest run should show `Complete`, and the output should be current.

## Rollback
If a manual backfill wrote incorrect data, follow the owning team's data correction process. Do not rerun a job that writes to external systems without checking for duplicates.

## Escalation
- **Owner:** the team that owns the job
- **Page when:** a billing or customer-facing report is missing
- **Escalate to the data platform team** if the output affects downstream reports
