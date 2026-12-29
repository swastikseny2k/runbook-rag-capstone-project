# Terraform Apply Fails with Provider Error

## Overview
A `terraform apply` stops partway because a provider API call fails. Some resources may be created and others not, leaving the state partially updated. Re-running without checking can create duplicates or break dependencies.

**Severity:** SEV3, SEV2 if the apply is needed for a production change
**Service:** Infrastructure as code (Terraform)

## Symptoms
- Apply output shows `Error:` from a provider, such as `429 Too Many Requests`, `already exists`, or `InvalidParameterValue`
- The apply exits non-zero partway through the plan
- Some resources appear in the cloud but not in state, or the reverse

## Prerequisites
- Access to the Terraform working directory and the state backend
- Cloud console or CLI access to verify resource state

## Diagnosis
1. Read the first error in the apply output, not the last one, since later errors are often caused by the first.
2. Check the state for resources created before the failure:
   ```bash
   terraform state list | tail -20
   ```
3. Compare the planned changes with the actual cloud state:
   ```bash
   terraform plan -refresh=true
   ```
4. For `already exists` errors, find the existing resource and decide whether to import it:
   ```bash
   aws <service> describe-<resource> --<id-flag> <name>
   ```

## Remediation
- **Rate limit (429):** wait, then re-run the apply. Reduce parallelism if it repeats:
  ```bash
  terraform apply -parallelism=5
  ```
- **Resource exists but is not in state:** import it, then plan again:
  ```bash
  terraform import <resource-address> <resource-id>
  terraform plan
  ```
- **Invalid parameter:** fix the configuration, then plan and apply.
- **Partial apply left resources orphaned:** do not delete them by hand before checking state. Use `terraform plan` to see what Terraform will do.

**Verify:**
```bash
terraform plan -detailed-exitcode
```
Exit code 0 means the state matches the configuration.

## Rollback
If a change must be undone, revert the configuration in version control and apply again. Do not edit the state file by hand. Use `terraform state rm` or `terraform state mv` only with review.

## Escalation
- **Owner:** the team that owns the stack
- **Page when:** a production change is partly applied and the service is affected
- **Escalate to the platform team** if the provider itself is failing for many stacks
