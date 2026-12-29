# Infrastructure Configuration Drift Detected

## Overview
The live infrastructure no longer matches what the infrastructure-as-code defines. The drift may come from a manual change in the console, an emergency fix, or an external system. The next apply could revert a needed change or fail.

**Severity:** SEV3 by default, SEV2 if the drift affects security groups, IAM, or networking
**Service:** Infrastructure as code (Terraform, CloudFormation, or equivalent)

## Symptoms
- A drift detection job or `terraform plan` reports changes that were not in the code
- A security group, IAM policy, or instance setting differs from the repository
- A later apply shows unexpected changes

## Prerequisites
- Read access to the cloud account and the infrastructure repository
- Terraform or CloudFormation access for the stack

## Diagnosis
1. Run a refresh-only plan to see the drift without changing anything:
   ```bash
   terraform plan -refresh-only -out=drift.tfplan
   terraform show drift.tfplan
   ```
2. For CloudFormation, start drift detection and read the results:
   ```bash
   aws cloudformation detect-stack-drift --stack-name <stack-name>
   aws cloudformation describe-stack-resource-drifts --stack-name <stack-name> --stack-resource-drift-status-filters MODIFIED DELETED
   ```
3. Check the cloud audit log for who made the change and when:
   ```bash
   aws cloudtrail lookup-events --lookup-attributes AttributeKey=ResourceName,AttributeValue=<resource-id> --max-results 10
   ```

## Remediation
- **Unauthorized or accidental change:** revert it by applying the code:
  ```bash
  terraform apply
  ```
- **Intentional emergency change that should stay:** update the code to match, and review it through a pull request before the next apply.
- **Change from an external system (autoscaling, a managed service):** add an ignore rule for that attribute, so the code does not fight it.
- **Security-relevant drift:** revert it immediately, then report it to the security team.

**Verify:**
```bash
terraform plan -detailed-exitcode
```
Exit code 0 means no changes remain.

## Rollback
If applying the code reverts a change that the team needed, restore the prior configuration from the cloud audit log and update the code instead of the console.

## Escalation
- **Owner:** the team that owns the stack
- **Page when:** drift affects production networking or IAM
- **Escalate to the security team** if the change was made by an unknown identity
