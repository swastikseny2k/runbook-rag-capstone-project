# CORS Misconfiguration Blocking Browser Requests

## Overview
Browser clients are blocked from calling the API because the response lacks the correct `Access-Control-Allow-Origin` header, or the preflight request fails. Server-to-server calls and curl still work.

**Severity:** SEV2 if the web app is broken for users, SEV3 for internal tools
**Service:** API gateway or service CORS configuration

## Symptoms
- Browser console shows `has been blocked by CORS policy`
- Requests succeed with curl but fail in the browser
- Preflight `OPTIONS` requests return 403 or 405

## Prerequisites
- Access to the API configuration or gateway settings
- Knowledge of the allowed frontend origins

## Diagnosis
1. Send a preflight request the way the browser does:
   ```bash
   curl -sI -X OPTIONS https://<api-host>/<path> \
     -H 'Origin: https://<frontend-origin>' \
     -H 'Access-Control-Request-Method: POST' \
     -H 'Access-Control-Request-Headers: content-type,authorization' | grep -i access-control
   ```
2. Check whether the `Access-Control-Allow-Origin` header matches the frontend origin exactly, including scheme and port.
3. Check whether a recent change removed the header or changed the allowed origin list.
4. Check whether a proxy or CDN strips the header:
   ```bash
   curl -sI https://<api-host>/<path> -H 'Origin: https://<frontend-origin>' | grep -i access-control
   ```

## Remediation
- **Origin missing from the allowlist:** add the exact origin, through configuration in version control, and redeploy.
- **Preflight rejected:** allow the `OPTIONS` method and the headers the client sends, such as `Authorization` and `Content-Type`.
- **Credentials with wildcard origin:** replace `*` with the explicit origin, because browsers reject wildcard origins with credentials.
- **Proxy stripping headers:** configure the proxy to pass the headers through.

**Verify:**
```bash
curl -sI -X OPTIONS https://<api-host>/<path> -H 'Origin: https://<frontend-origin>' \
  -H 'Access-Control-Request-Method: POST' | grep -i 'access-control-allow-origin'
```
The header should show the frontend origin.

## Rollback
Restore the previous allowlist from version control. Do not allow `*` with credentials to make the error go away.

## Escalation
- **Owner:** the team that owns the API gateway or service
- **Page when:** the production web app cannot call the API
- **Escalate to the security team** before adding any broad origin pattern
