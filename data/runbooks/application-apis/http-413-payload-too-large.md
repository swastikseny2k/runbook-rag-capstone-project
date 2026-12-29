# HTTP 413 Payload Too Large Errors

## Overview
Requests are rejected with `413 Request Entity Too Large` because the body exceeds a limit set at the gateway, the ingress, or the application. Uploads and bulk API calls fail.

**Severity:** SEV3, SEV2 if a core workflow such as uploads is blocked
**Service:** Ingress, API gateway, or application body size limits

## Symptoms
- Clients receive 413 responses for large requests that previously succeeded
- Ingress or gateway logs show `client intended to send too large body`
- Failures started after a config change or a new client release

## Prerequisites
- `kubectl` access to the ingress namespace
- Access to the application's configuration

## Diagnosis
1. Confirm the 413 comes from the ingress or the application:
   ```bash
   curl -s -o /dev/null -w '%{http_code}\n' -X POST https://<host>/<path> --data-binary @<large-file>
   ```
2. Check the configured body size limit on the ingress:
   ```bash
   kubectl -n <namespace> get ingress <ingress-name> -o jsonpath='{.metadata.annotations}{"\n"}' | tr ',' '\n' | grep -i body
   ```
3. Check the application's own limit in its configuration.
4. Check recent changes to the ingress or gateway configuration:
   ```bash
   git log --oneline -5 -- <ingress-config-path>
   ```

## Remediation
- **Ingress limit too low:** raise it for the affected route only:
  ```bash
  kubectl -n <namespace> annotate ingress <ingress-name> nginx.ingress.kubernetes.io/proxy-body-size=20m --overwrite
  ```
- **Application limit too low:** raise it in the configuration and redeploy.
- **Clients sending too much at once:** ask them to use chunked or multipart upload.
- **Keep the limit as small as possible** for routes that do not need large bodies.

**Verify:**
```bash
curl -s -o /dev/null -w '%{http_code}\n' -X POST https://<host>/<path> --data-binary @<test-file-under-new-limit>
```
The response should be the expected success code, not 413.

## Rollback
Restore the previous limit by reverting the annotation or configuration:
```bash
kubectl -n <namespace> annotate ingress <ingress-name> nginx.ingress.kubernetes.io/proxy-body-size=1m --overwrite
```

## Escalation
- **Owner:** the owning application team, with the platform team for ingress limits
- **Page when:** a production upload workflow is blocked
- **Escalate to the security team** if the limit change allows large requests on sensitive endpoints
