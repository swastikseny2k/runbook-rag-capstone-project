# KMS Key Access Denied

## Overview
A service cannot encrypt or decrypt data because it lacks permission to use an AWS KMS key. The failure affects anything that depends on the key, such as encrypted S3 objects, databases, secrets, and EBS volumes.

**Severity:** SEV2 for production data paths, SEV3 otherwise
**Service:** AWS KMS and dependent services

## Symptoms
- Errors: `AccessDeniedException` when calling `kms:Decrypt` or `kms:GenerateDataKey`
- Application fails to read encrypted data or start
- Failure appeared after a key policy or grant change, or a key was disabled

## Prerequisites
- AWS CLI access with KMS read permissions
- Knowledge of the role the workload uses

## Diagnosis
1. Check the key state:
   ```bash
   aws kms describe-key --key-id <key-id> --query 'KeyMetadata.{State:KeyState,Enabled:Enabled}'
   ```
2. Read the key policy:
   ```bash
   aws kms get-key-policy --key-id <key-id> --policy-name default --output text
   ```
3. Check grants on the key:
   ```bash
   aws kms list-grants --key-id <key-id>
   ```
4. Simulate the decrypt for the workload's role:
   ```bash
   aws iam simulate-principal-policy --policy-source-arn <role-arn> --action-names kms:Decrypt \
     --resource-arns <key-arn>
   ```

## Remediation
- **Key disabled or pending deletion:** re-enable it after confirming with the owner:
  ```bash
  aws kms enable-key --key-id <key-id>
  ```
- **Role not in key policy:** add the role as a principal in the key policy, through infrastructure as code.
- **Role lacks the IAM permission:** add `kms:Decrypt` for the key ARN to the role's policy.
- **Cross-account access:** the key policy and the caller's IAM policy must both allow the action.

**Verify:**
```bash
aws kms encrypt --key-id <key-id> --plaintext "test" --query CiphertextBlob --output text >/dev/null && echo allowed
```
Run this from the workload's role or a session that assumes it. Do not use an admin session for the test.

## Rollback
Revert the key policy change through version control. If a key was re-enabled and the owner did not approve, disable it again and report the event.

## Escalation
- **Owner:** the team that owns the key
- **Page when:** production data reads or writes fail because of key access
- **Escalate to the security team** before changing any key policy
