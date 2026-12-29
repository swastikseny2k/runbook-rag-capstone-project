# Canary Rollout Failed Analysis

## Overview
A canary deployment failed its automated analysis, so the rollout halted or rolled back. The new version is receiving a limited share of traffic, and the failure needs investigation before retrying.

**Severity:** SEV2 if the canary is causing user errors, SEV3 if it was halted safely
**Service:** Progressive delivery (Argo Rollouts, Flagger, or a service mesh-based canary)

## Symptoms
- Rollout status shows `Degraded` or `Aborted`
- Analysis run failed on error rate, latency, or a custom metric
- Traffic has returned to the stable version

## Prerequisites
- `kubectl` access to the namespace, and access to the rollout controller's dashboard
- Access to the metrics used by the analysis

## Diagnosis
1. Check the rollout status:
   ```bash
   kubectl -n <namespace> get rollout <rollout-name>
   kubectl -n <namespace> describe rollout <rollout-name> | sed -n '/Conditions/,$p' | head -40
   ```
2. Find the failed analysis run and its measured values:
   ```bash
   kubectl -n <namespace> get analysisrun --sort-by=.metadata.creationTimestamp | tail -5
   kubectl -n <namespace> describe analysisrun <analysis-run-name>
   ```
3. Compare canary and stable error rate and latency in the metrics dashboard for the rollout window.
4. Check the canary pods' logs for errors:
   ```bash
   kubectl -n <namespace> logs -l rollouts-pod-template-hash=<canary-hash> --tail=100
   ```

## Remediation
- **Real regression in the new version:** keep the rollout aborted, and send the failing change back to the owning team.
- **Analysis threshold too strict for normal variance:** raise the threshold or lengthen the analysis window, then retry. Record the change in the review.
- **Canary pods unhealthy from a config problem:** fix the config, then retry the rollout.
- **Restore the stable version completely:**
  ```bash
  kubectl -n <namespace> argo rollouts abort <rollout-name>
  ```

**Verify:**
```bash
kubectl -n <namespace> get rollout <rollout-name>
```
The status should show `Healthy` on the stable revision, or `Progressing` on a new canary after the fix.

## Rollback
The stable version is already serving traffic after an abort. If the stable version also fails, roll back the rollout to the previous revision:
```bash
kubectl -n <namespace> argo rollouts undo <rollout-name>
```

## Escalation
- **Owner:** the team that owns the service
- **Page when:** a canary failure is causing user-facing errors on the stable version
- **Escalate to the platform team** if the analysis provider itself is failing
