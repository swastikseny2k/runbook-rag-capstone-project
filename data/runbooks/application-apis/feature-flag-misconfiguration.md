# Feature Flag Misconfiguration

## Overview
A feature flag is set in a way that exposes an unfinished feature, disables a required one, or targets the wrong users. The change may be a simple toggle, a rollout percentage, or a targeting rule.

**Severity:** SEV1 if it exposes unfinished or unsafe functionality to all users, SEV2 otherwise
**Service:** Feature flag service (LaunchDarkly, Unleash, or an internal system)

## Symptoms
- Users see a feature that should not be visible yet
- A required feature is disabled for some or all users
- Error rate or support tickets rise after a flag change

## Prerequisites
- Read and write access to the flag service, with the owner's approval for changes
- Access to the change history for the flag

## Diagnosis
1. Check the flag's current state and recent changes:
   ```bash
   curl -s -H "Authorization: $FLAG_API_TOKEN" https://<flag-service>/api/v2/flags/<project>/<flag-key> | python3 -c 'import sys,json;d=json.load(sys.stdin);print(d["environments"]["production"]["on"], d["environments"]["production"].get("rules"))'
   ```
2. Review the audit log for the flag to see who changed it, and when:
   ```bash
   curl -s -H "Authorization: $FLAG_API_TOKEN" "https://<flag-service>/api/v2/auditlog?resource=flag:<flag-key>" | head -50
   ```
3. Compare the flag's targeting rules with the intended rollout plan in the ticket.
4. Check whether the application treats the flag's default value correctly when the flag service is unreachable.

## Remediation
- **Flag turned on by mistake:** turn it off:
  ```bash
  curl -s -X PATCH -H "Authorization: $FLAG_API_TOKEN" -H 'Content-Type: application/json' \
    -d '[{"op":"replace","path":"/environments/production/on","value":false}]' \
    https://<flag-service>/api/v2/flags/<project>/<flag-key>
  ```
- **Rollout percentage too high:** reduce it to the planned value.
- **Targeting rule too broad:** narrow it to the intended segment.
- **Required feature disabled:** turn it back on, and check the dependent services.

**Verify:**
Check the flag's state in the flag service UI, and confirm the affected users' behavior and error rate return to normal.

## Rollback
Flag changes can be reverted from the audit log. Restore the previous targeting rules and percentage if the first change was intended.

## Escalation
- **Owner:** the team that owns the feature flag
- **Page when:** users are exposed to an unfinished or unsafe feature
- **Escalate to the product owner** to confirm the intended rollout state
