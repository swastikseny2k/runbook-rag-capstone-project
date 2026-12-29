# Terraform State Lock Stuck

## Overview
A Terraform run was interrupted, leaving a lock in the remote state backend. Every later plan or apply fails with `Error acquiring the state lock` until the lock is removed.

**Severity:** SEV3, SEV2 if an apply is needed for an active incident
**Service:** Infrastructure as code (Terraform with remote state, for example S3 with DynamoDB locking)

## Symptoms
- `terraform plan` fails with `Error: Error acquiring the state lock`
- The error shows a lock ID, operation type, who held the lock, and when
- No Terraform process is running on the original machine

## Prerequisites
- Confirmation from the person or pipeline that held the lock that it is no longer running
- Access to the state backend (for example DynamoDB and S3)

## Diagnosis
1. Read the lock details from the error message, including the lock ID, `Who`, and `Created`.
2. Confirm no running pipeline holds the lock. Check the CI system for an active job on the same stack.
3. For S3 with DynamoDB locking, inspect the lock item:
   ```bash
   aws dynamodb get-item --table-name <lock-table> --key '{"LockID":{"S":"<state-path>"}}' --region <region>
   ```
4. Check whether the interrupted run left the state partly updated:
   ```bash
   terraform state list | head -20
   ```

## Remediation
- **Confirm the lock is stale** (no running job, and the holder has agreed), then release it:
  ```bash
  terraform force-unlock <lock-id>
  ```
- **If DynamoDB still shows the lock after force-unlock:** delete the item after checking it again:
  ```bash
  aws dynamodb delete-item --table-name <lock-table> --key '{"LockID":{"S":"<state-path>"}}' --region <region>
  ```
- **State may be inconsistent after an interrupted apply:** run a refresh-only plan to see drift before any apply:
  ```bash
  terraform plan -refresh-only
  ```

**Verify:**
```bash
terraform plan -lock-timeout=30s
```
The plan should run without a lock error.

## Rollback
If a force-unlock was done too early and another run starts writing state, stop both runs. Restore the state file from the backend's version history:
```bash
aws s3api list-object-versions --bucket <state-bucket> --prefix <state-path> --max-items 5
```
Restore a prior version only after the incident commander approves.

## Escalation
- **Owner:** the team that owns the Terraform stack
- **Page when:** the lock blocks an apply needed for a production incident
- **Escalate to the platform team** if the lock came from a shared pipeline or affects several stacks
