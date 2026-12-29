# JWT Validation Failures Spike

## Overview
Requests are being rejected because their JWT access tokens fail validation. Users are logged out or cannot reach protected endpoints. Typical causes are a key rotation the service has not picked up, clock skew, or a changed issuer or audience.

**Severity:** SEV1 if most authenticated traffic fails, SEV2 otherwise
**Service:** API authentication middleware and the identity provider

## Symptoms
- Spike in `401 Unauthorized` responses on authenticated routes
- Logs show `Invalid signature`, `Token expired`, `invalid audience`, or `unknown key id`
- Failures began at a specific time, often matching a key rotation or a deploy

## Prerequisites
- Access to the service logs and the identity provider's JWKS endpoint
- A sample token from an affected user (never share it)

## Diagnosis
1. Read the exact validation error from recent logs:
   ```bash
   kubectl -n <namespace> logs deploy/<service> --since=15m | grep -Ei 'jwt|token|signature|audience|issuer' | sed -E 's/eyJ[A-Za-z0-9_.-]+/<token>/g' | sort | uniq -c | sort -rn | head
   ```
2. Check the key IDs the identity provider publishes:
   ```bash
   curl -s https://<idp-domain>/.well-known/jwks.json | python3 -c 'import sys,json;print([k["kid"] for k in json.load(sys.stdin)["keys"]])'
   ```
3. Decode the header of a failing token (the header contains only the key ID and algorithm):
   ```bash
   echo "<token-header-part>" | base64 -d 2>/dev/null
   ```
4. Check the service's JWKS cache age and clock offset:
   ```bash
   kubectl -n <namespace> exec deploy/<service> -- date -u
   ```

## Remediation
- **New signing key not loaded:** force the service to refresh its JWKS cache, or restart it:
  ```bash
  kubectl -n <namespace> rollout restart deployment/<service>
  ```
- **Clock skew:** fix NTP on the affected hosts (see the NTP clock skew runbook).
- **Issuer or audience changed:** update the expected values in the service configuration and redeploy.
- **Recent deploy changed validation:** roll back.

**Verify:**
```bash
kubectl -n <namespace> logs deploy/<service> --since=5m | grep -ci 'invalid signature'
```
The count should be zero, and the 401 rate should return to baseline.

## Rollback
Roll back the deploy or restore the previous configuration. Do not disable signature verification to restore access. That creates a serious security hole.

## Escalation
- **Owner:** the service's owning team, with the identity team for the provider
- **Page when:** authenticated traffic failure rate is above 10% for more than 5 minutes
- **Escalate to the security team** for any change that touches signature verification
