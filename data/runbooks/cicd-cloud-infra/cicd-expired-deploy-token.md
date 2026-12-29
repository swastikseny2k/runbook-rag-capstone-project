# Expired Deployment Token

## Overview
A personal access token or service token used by the deployment pipeline has expired or been revoked. Deploys fail at authentication, and no new releases can ship.

**Severity:** SEV2 if production deploys are blocked, SEV3 otherwise
**Service:** CI/CD pipeline and source control or artifact service authentication

## Symptoms
- Pipeline fails with `401 Unauthorized` or `Bad credentials` on the deploy step
- Git clone or artifact push fails at authentication
- Failure began on a specific date, often matching the token's expiry

## Prerequisites
- Admin access to the CI system's secrets store
- Ability to create a token under the service account or GitHub App

## Diagnosis
1. Check the pipeline log for the exact authentication error.
2. Test the token without printing it (replace the variable with the secret name used in CI):
   ```bash
   curl -s -o /dev/null -w '%{http_code}\n' -H "Authorization: Bearer $DEPLOY_TOKEN" https://api.github.com/user
   ```
3. Confirm when the secret was last rotated in the CI system:
   ```bash
   gh secret list --repo <org>/<repo>
   ```
4. Check whether the token belongs to a user who has left the organization.

## Remediation
- **Token expired:** create a new token under the service account, with the minimum scopes needed for deployment. Store it in the CI secret:
  ```bash
  gh secret set DEPLOY_TOKEN --repo <org>/<repo> --body "$NEW_TOKEN"
  ```
- **Preferred long-term fix:** replace the personal token with a GitHub App or OIDC-based federation, so no long-lived token is needed.
- **Re-run the failed deploy** after the secret is updated:
  ```bash
  gh run rerun <run-id> --failed --repo <org>/<repo>
  ```

**Verify:**
```bash
gh run view <run-id> --repo <org>/<repo> --log | tail -20
```
The deploy step should pass.

## Rollback
If the new token has the wrong scope, revoke it and restore the previous secret value only if it is still valid. Do not reuse tokens that were exposed in logs. Revoke them.

## Escalation
- **Owner:** the platform team that manages CI secrets
- **Page when:** production deploys are blocked
- **Escalate to the security team** if a token appears in logs or was exposed
