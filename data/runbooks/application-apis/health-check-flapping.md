# Health Check Flapping

## Overview
A service's health check alternates between passing and failing. The load balancer removes and adds targets repeatedly, which causes errors and capacity loss. The health check itself is often too strict or depends on something slow.

**Severity:** SEV2 if it causes user-facing errors, SEV3 otherwise
**Service:** Load balancer health checks on web and API services

## Symptoms
- Load balancer target health alternates between `healthy` and `unhealthy`
- Intermittent 502 or 503 errors during the flapping
- Health check logs show timeouts or failures from a dependency check

## Prerequisites
- Access to the load balancer target group
- `kubectl` access to the service namespace

## Diagnosis
1. Check the target group health history:
   ```bash
   aws elbv2 describe-target-health --target-group-arn <target-group-arn>
   ```
2. Test the health endpoint directly and time it:
   ```bash
   kubectl -n <namespace> exec deploy/<service> -- curl -s -o /dev/null -w '%{http_code} %{time_total}s\n' localhost:<port>/healthz
   ```
3. Check what the health endpoint depends on, such as a database or cache. A slow dependency makes the check time out.
4. Check the health check settings: interval, timeout, healthy threshold, and unhealthy threshold.
   ```bash
   aws elbv2 describe-target-groups --target-group-arns <target-group-arn> --query 'TargetGroups[0].{Path:HealthCheckPath,Timeout:HealthCheckTimeoutSeconds,Interval:HealthCheckIntervalSeconds,Unhealthy:UnhealthyThresholdCount}'
   ```

## Remediation
- **Health check depends on a slow dependency:** make the health endpoint check only that the process can serve traffic. Move dependency checks to a separate endpoint.
- **Timeout too short:** raise the health check timeout and interval.
- **Unhealthy threshold too low:** raise it to 3 or more consecutive failures.
- **Pods starved of CPU:** raise the resource limit, see the high load runbook.

**Verify:**
```bash
aws elbv2 describe-target-health --target-group-arn <target-group-arn> --query 'TargetHealthDescriptions[].TargetHealth.State'
```
All targets should stay `healthy` over a 15-minute window.

## Rollback
Restore the previous health check configuration if the new settings hide real failures. Do not remove the health check to stop the flapping.

## Escalation
- **Owner:** the service's owning team
- **Page when:** user-facing errors come from targets being removed and added
- **Escalate to the platform team** for load balancer configuration changes
