# CI Pipeline Fails: Missing Secret or Variable

## Overview
A pipeline step fails because a required secret or environment variable is missing or empty in the CI system. Jobs fail early with a configuration error, often after a repository is renamed or a secret is rotated.

**Severity:** SEV3, SEV2 if it blocks a production deploy
**Service:** CI/CD pipelines

## Symptoms
- Pipeline logs show `secret not found`, `variable is empty`, or a failed authentication with an empty token
- The failure started after a repository move, environment change, or secret rotation
- Other jobs in the same repository still pass

## Prerequisites
- Admin access to the repository or environment secrets in the CI system

## Diagnosis
1. Check the failing job's log for the variable name (never print the value):
   ```bash
   gh run view <run-id> --repo <org>/<repo> --log-failed | grep -Ei 'secret|variable|empty|not set' | head -20
   ```
2. List the secrets defined for the repository and environment:
   ```bash
   gh secret list --repo <org>/<repo>
   gh secret list --env <environment> --repo <org>/<repo>
   ```
3. Confirm the job targets the right environment, since environment secrets are only visible to jobs in that environment.
4. Check whether the secret was defined at the organization level and the repository is no longer included.

## Remediation
- **Secret missing:** get the value from the secrets owner or source vault, then set it:
  ```bash
  gh secret set <SECRET_NAME> --repo <org>/<repo> --env <environment>
  ```
  Enter the value at the prompt, or pipe it from a secure source. Do not paste it into chat or tickets.
- **Environment mismatch:** update the workflow to reference the correct environment.
- **Organization secret not shared:** grant the repository access in the organization secrets settings.
- **Re-run the failed job** after the change:
  ```bash
  gh run rerun <run-id> --failed --repo <org>/<repo>
  ```

**Verify:**
```bash
gh run view <run-id> --repo <org>/<repo>
```
The job should pass the step that failed.

## Rollback
If the wrong value was set, replace it with the correct value from the vault. Revoke any credential that was exposed in a log.

## Escalation
- **Owner:** the team that owns the repository
- **Page when:** a production deploy is blocked
- **Escalate to the security team** if a secret value appeared in logs
