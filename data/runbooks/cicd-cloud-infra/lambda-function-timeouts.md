# Lambda Function Timing Out

## Overview
A Lambda function is hitting its configured timeout, so invocations fail partway through their work. Downstream data may be incomplete, and retries can multiply the load.

**Severity:** SEV2 for user-facing or order-processing functions, SEV3 for batch jobs
**Service:** AWS Lambda

## Symptoms
- CloudWatch shows `Task timed out after <n> seconds` in function logs
- Error rate and duration metrics spike near the timeout value
- Event source (SQS, Kinesis, or API Gateway) shows retries or errors

## Prerequisites
- AWS CLI access with Lambda and CloudWatch read permissions

## Diagnosis
1. Check the function's configured timeout and memory:
   ```bash
   aws lambda get-function-configuration --function-name <function> --query '{Timeout:Timeout,Memory:MemorySize}'
   ```
2. Find recent timeout messages in the logs:
   ```bash
   aws logs filter-log-events --log-group-name /aws/lambda/<function> \
     --filter-pattern '"Task timed out"' --start-time $(date -d '-1 hour' +%s000) --max-items 10
   ```
3. Check duration metrics, to see whether invocations are slow or just hitting the limit:
   ```bash
   aws cloudwatch get-metric-statistics --namespace AWS/Lambda --metric-name Duration \
     --dimensions Name=FunctionName,Value=<function> --start-time $(date -u -d '-1 hour' +%FT%TZ) \
     --end-time $(date -u +%FT%TZ) --period 300 --statistics Maximum
   ```
4. Check whether the function waits on a slow downstream service or database connection.

## Remediation
- **Timeout too low for normal work:** raise it, staying below the event source's visibility timeout:
  ```bash
  aws lambda update-function-configuration --function-name <function> --timeout 60
  ```
- **Too little CPU:** increase memory, which also increases CPU allocation:
  ```bash
  aws lambda update-function-configuration --function-name <function> --memory-size 1024
  ```
- **Slow downstream call:** add a timeout on the client call, and reuse connections across invocations instead of reconnecting each time.
- **Large batch per invocation:** reduce the batch size on the event source mapping.

**Verify:**
```bash
aws cloudwatch get-metric-statistics --namespace AWS/Lambda --metric-name Errors \
  --dimensions Name=FunctionName,Value=<function> --start-time $(date -u -d '-30 min' +%FT%TZ) \
  --end-time $(date -u +%FT%TZ) --period 300 --statistics Sum
```
Errors should return to zero.

## Rollback
Restore the previous timeout and memory settings if the higher values increase cost without fixing the issue:
```bash
aws lambda update-function-configuration --function-name <function> --timeout <previous> --memory-size <previous>
```

## Escalation
- **Owner:** the team that owns the function
- **Page when:** order or user-facing processing is failing for more than 10 minutes
- **Escalate to the owning team of the downstream service** if the timeouts come from that service
