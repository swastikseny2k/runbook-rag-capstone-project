# Cloud Service Quota Reached

## Overview
A cloud account has hit a service quota, such as the number of VPCs, Elastic IPs, or vCPUs. New resources cannot be created, which blocks deployments and scaling.

**Severity:** SEV2 when blocking production, SEV3 otherwise
**Service:** Cloud account quotas (AWS Service Quotas)

## Symptoms
- Errors such as `LimitExceeded`, `VcpuLimitExceeded`, or `AddressLimitExceeded`
- Terraform or autoscaling fails to create a resource
- Usage is at or near the quota on the service quotas dashboard

## Prerequisites
- AWS CLI access with Service Quotas read permissions
- Access to request quota increases for the account

## Diagnosis
1. Find the quota that was hit in the error message or the activity log.
2. Check the current quota value:
   ```bash
   aws service-quotas get-service-quota --service-code <service-code> --quota-code <quota-code> \
     --query 'Quota.{Name:QuotaName,Value:Value}'
   ```
3. Check current usage, if the service publishes it:
   ```bash
   aws cloudwatch get-metric-statistics --namespace AWS/Usage --metric-name ResourceCount \
     --dimensions Name=Service,Value=<service> Name=Type,Value=Resource Name=Resource,Value=<resource> \
     --start-time $(date -u -d '-1 hour' +%FT%TZ) --end-time $(date -u +%FT%TZ) --period 300 --statistics Maximum
   ```
4. Check for orphaned resources that can be cleaned up, such as unattached Elastic IPs or old test environments.

## Remediation
- **Orphaned resources:** delete the ones confirmed unused, with the owner's approval.
- **Legitimate growth:** request an increase:
  ```bash
  aws service-quotas request-service-quota-increase --service-code <service-code> \
    --quota-code <quota-code> --desired-value <new-value>
  ```
- **Urgent need:** move a non-critical workload to another region or account while the increase is processed.

**Verify:**
```bash
aws service-quotas get-requested-service-quota-change --request-id <request-id> --query 'RequestedQuota.Status'
```
The status should move to `APPROVED` or `CASE_CLOSED`, and the blocked resource should create successfully.

## Rollback
If you deleted resources that turned out to be needed, recreate them from infrastructure as code. Check the deletion against the audit log first.

## Escalation
- **Owner:** the cloud account owner
- **Page when:** a production scaling event or deployment is blocked by a quota
- **Escalate to the cloud provider's support** if an increase request is not approved within the expected time
