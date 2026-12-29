# S3 AccessDenied Errors

## Overview
A service or user gets `AccessDenied` when reading or writing an S3 object. The cause can be the IAM identity policy, the bucket policy, a missing KMS permission, or an explicit deny in an organization policy.

**Severity:** SEV2 for production data paths, SEV3 otherwise
**Service:** Amazon S3 access from applications, CI, and users

## Symptoms
- Application logs show `AccessDenied: Access Denied` or `403 Forbidden`
- `aws s3 cp` fails for a specific bucket or prefix
- The failure started after a policy, role, or bucket change

## Prerequisites
- AWS CLI access with IAM read permissions
- Knowledge of the role or user the workload uses

## Diagnosis
1. Confirm the identity making the call:
   ```bash
   aws sts get-caller-identity
   ```
2. Test the exact operation and read the error:
   ```bash
   aws s3api head-object --bucket <bucket> --key <key>
   ```
3. Simulate the policy decision for that identity and action:
   ```bash
   aws iam simulate-principal-policy --policy-source-arn <role-arn> \
     --action-names s3:GetObject --resource-arns arn:aws:s3:::<bucket>/<key>
   ```
4. Check the bucket policy and public access block:
   ```bash
   aws s3api get-bucket-policy --bucket <bucket> --query Policy --output text
   aws s3api get-public-access-block --bucket <bucket>
   ```
5. If the object is encrypted with KMS, check the key policy allows the role:
   ```bash
   aws kms describe-key --key-id <key-id> --query 'KeyMetadata.KeyState'
   ```

## Remediation
- **Missing action in the role policy:** add the minimum required action and resource, then apply through infrastructure as code:
  ```bash
  aws iam put-role-policy --role-name <role> --policy-name s3-read --policy-document file://s3-read.json
  ```
- **Bucket policy explicitly denies the role:** remove the deny or add an exception for the role, after review.
- **KMS permission missing:** add `kms:Decrypt` for the key to the role and the key policy.
- **Organization service control policy blocks the action:** request an exception from the cloud governance team.

**Verify:**
```bash
aws s3api head-object --bucket <bucket> --key <key>
```
The command should return object metadata.

## Rollback
Revert the policy change through version control:
```bash
aws iam put-role-policy --role-name <role> --policy-name s3-read --policy-document file://previous-policy.json
```
Do not widen access to `s3:*` or `Resource: *` to fix the problem.

## Escalation
- **Owner:** the team that owns the bucket or the role
- **Page when:** a production data path is denied for more than 10 minutes
- **Escalate to the security team** for any policy change that grants broader access
