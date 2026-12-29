# IAM AssumeRole Failure

## Overview
A workload or CI job cannot assume an IAM role, so it cannot get temporary credentials. Deployments and service calls fail with `AccessDenied` on `sts:AssumeRole`.

**Severity:** SEV2 when production pipelines or services depend on it
**Service:** AWS IAM and STS, including OIDC federation from CI

## Symptoms
- Error: `An error occurred (AccessDenied) when calling the AssumeRole operation`
- CI job fails at the credentials step, or the workload logs an STS error
- Failure started after a trust policy or role change

## Prerequisites
- AWS CLI access with IAM read permissions
- Knowledge of the role's trust policy and the calling identity

## Diagnosis
1. Confirm the identity making the call:
   ```bash
   aws sts get-caller-identity
   ```
2. Read the target role's trust policy:
   ```bash
   aws iam get-role --role-name <role-name> --query 'Role.AssumeRolePolicyDocument'
   ```
3. Attempt the assume-role call and read the full error:
   ```bash
   aws sts assume-role --role-arn <role-arn> --role-session-name diag-test
   ```
4. For CI using OIDC, confirm the subject claim matches the trust policy condition. The claim usually looks like `repo:<org>/<repo>:ref:refs/heads/main`.
5. Check the session duration limit:
   ```bash
   aws iam get-role --role-name <role-name> --query 'Role.MaxSessionDuration'
   ```

## Remediation
- **Trust policy missing the caller:** add the principal or OIDC subject condition for the repository or workload, then apply the change through infrastructure as code.
- **OIDC subject mismatch (for example a renamed branch):** update the `sub` condition to match the actual claim.
- **Identity policy on the caller missing `sts:AssumeRole`:** add it, scoped to the role ARN.
- **Role deleted and recreated:** the trust policy must be reapplied. Check the stack history for the change.

**Verify:**
```bash
aws sts assume-role --role-arn <role-arn> --role-session-name verify --query 'Credentials.Expiration'
```
The command should return an expiration time.

## Rollback
Restore the previous trust policy from version control:
```bash
aws iam update-assume-role-policy --role-name <role-name> --policy-document file://previous-trust.json
```
Avoid trust policies that accept any repository or any principal in the account.

## Escalation
- **Owner:** the team that owns the role
- **Page when:** production deployments are blocked
- **Escalate to the security team** before broadening any trust condition
