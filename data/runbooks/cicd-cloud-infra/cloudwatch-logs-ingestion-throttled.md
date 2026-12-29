# CloudWatch Logs Ingestion Throttled

## Overview
Log ingestion into CloudWatch is being throttled, so application logs are delayed or dropped. Monitoring and alerting based on logs go blind until ingestion recovers.

**Severity:** SEV3, SEV2 if alerts depend on the logs
**Service:** Amazon CloudWatch Logs and the log shipping agent (Fluent Bit, CloudWatch agent, or Lambda forwarder)

## Symptoms
- Agent logs show `ThrottlingException` or `Rate exceeded` on `PutLogEvents`
- Log events appear minutes late in CloudWatch
- Log volume graph shows a sudden spike from one application

## Prerequisites
- AWS CLI access with CloudWatch Logs read permissions
- Access to the log shipping agent configuration

## Diagnosis
1. Check the shipping agent logs for throttling:
   ```bash
   kubectl -n logging logs ds/fluent-bit --since=30m | grep -i throttl | tail -10
   ```
2. Find the log groups with the largest ingestion:
   ```bash
   aws cloudwatch get-metric-statistics --namespace AWS/Logs --metric-name IncomingBytes \
     --dimensions Name=LogGroupName,Value=<log-group> --start-time $(date -u -d '-1 hour' +%FT%TZ) \
     --end-time $(date -u +%FT%TZ) --period 300 --statistics Sum
   ```
3. Identify the application producing the spike, by checking its recent log output:
   ```bash
   kubectl -n <namespace> logs deploy/<app> --since=10m | wc -l
   ```

## Remediation
- **Application logging too much:** reduce its log level, or stop a debug logging flag that was left on:
  ```bash
  kubectl -n <namespace> set env deployment/<app> LOG_LEVEL=warn
  ```
- **Agent sending too fast:** add buffering and retry backoff in the agent configuration, then reload it.
- **Legitimate growth:** request a higher throughput quota, or split the log group so the load spreads across streams.
- **Filter noisy health check logs** at the agent, so they are not shipped.

**Verify:**
```bash
kubectl -n logging logs ds/fluent-bit --since=5m | grep -ci throttl
```
The count should be zero, and recent events should appear in CloudWatch within a minute.

## Rollback
Restore the previous log level if the lower level hides information needed for debugging:
```bash
kubectl -n <namespace> set env deployment/<app> LOG_LEVEL=<previous-level>
```

## Escalation
- **Owner:** the owning application team for log volume, the platform team for the agent
- **Page when:** alerts that depend on logs are delayed for more than 15 minutes
- **Escalate to the cloud account owner** for quota changes
