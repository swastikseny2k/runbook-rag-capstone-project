# API Breaking Change Causing Client Errors

## Overview
A release changed the API's request or response shape in a way that existing clients do not expect. Clients get 400 errors, parsing failures, or missing fields after the deploy.

**Severity:** SEV2 if client traffic is failing, SEV3 if limited to one client
**Service:** Public or internal API

## Symptoms
- Spike in `400 Bad Request` or `422 Unprocessable Entity` responses after a deploy
- Client logs show parsing errors such as `KeyError` or `missing required field`
- Failures began with a specific release

## Prerequisites
- Access to the API logs and deployment history
- Contact information for the owners of the main clients

## Diagnosis
1. Check the deploy history and the time of the first errors:
   ```bash
   kubectl -n <namespace> rollout history deployment/<api>
   ```
2. Group 4xx responses by endpoint and status:
   ```bash
   kubectl -n <namespace> logs deploy/<api> --since=30m | grep -E ' (400|422) ' | awk '{print $NF, $0}' | cut -c1-160 | sort | uniq -c | sort -rn | head
   ```
3. Compare the current response for one endpoint with the previous version's contract. Use the API's versioned schema file in version control:
   ```bash
   git diff <previous-tag> <current-tag> -- api/schema/<endpoint>.json
   ```
4. Identify which clients send the failing requests, using the client identifier in the logs.

## Remediation
- **Breaking change in the release:** roll back to the previous version:
  ```bash
  kubectl -n <namespace> rollout undo deployment/<api>
  ```
- **Change was intended:** restore the old shape on the old version path, and release the new shape under a new version.
- **Client sends a new field the API rejects:** accept unknown fields, as a tolerant reader, and redeploy.
- **Notify affected clients** with the migration details, even after the rollback.

**Verify:**
```bash
kubectl -n <namespace> logs deploy/<api> --since=5m | grep -cE ' (400|422) '
```
The count should return to its baseline.

## Rollback
Roll forward with a fix once the client impact is understood. Keep the rollback in place until the fix passes the contract tests for the affected clients.

## Escalation
- **Owner:** the API owning team
- **Page when:** a client integration is failing in production
- **Escalate to the client owners** with the migration guidance and the expected timeline
