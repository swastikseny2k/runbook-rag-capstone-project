# Session Store Unavailable

## Overview
The shared session store (usually Redis or a database table) cannot be reached, so users are logged out or cannot log in. Requests that need a session fail even though the application is running.

**Severity:** SEV1 for a login outage, SEV2 for degraded session handling
**Service:** Session storage used by web applications and APIs

## Symptoms
- Users are logged out repeatedly
- Login succeeds but the next request shows an anonymous user
- Logs show `session store unavailable`, `connection refused`, or `WRONGTYPE` errors

## Prerequisites
- `kubectl` access to the application namespace
- Access to the session store's metrics and connection details

## Diagnosis
1. Test connectivity from the application pod:
   ```bash
   kubectl -n <namespace> exec deploy/<web-app> -- nc -zv <session-store-host> 6379
   ```
2. Check the session store's health:
   ```bash
   redis-cli -h <session-store-host> PING
   redis-cli -h <session-store-host> INFO memory | grep -E 'used_memory_human|maxmemory_human'
   ```
3. Check the application logs for the exact error:
   ```bash
   kubectl -n <namespace> logs deploy/<web-app> --since=10m | grep -Ei 'session' | sort | uniq -c | sort -rn | head
   ```
4. Check whether the session store is out of memory, which causes writes to fail (see the Redis OOM runbook).

## Remediation
- **Store unreachable:** fix the network path or security group, then the application reconnects.
- **Store out of memory:** free memory by checking for session keys without TTL, then raise the limit or scale the store.
- **Store failover in progress:** wait for the new primary, and confirm the application uses the endpoint that follows failover.
- **Application pointing at the wrong store:** correct the connection setting and restart the pods:
  ```bash
  kubectl -n <namespace> rollout restart deployment/<web-app>
  ```

**Verify:**
```bash
kubectl -n <namespace> logs deploy/<web-app> --since=2m | grep -ci 'session store unavailable'
```
The count should be zero, and users should stay logged in across requests.

## Rollback
Restore the previous connection configuration if the change caused the failure. Do not switch to in-memory sessions in production, since that logs users out on every restart and breaks horizontal scaling.

## Escalation
- **Owner:** the platform team for the session store, the application team for the connection
- **Page immediately:** users cannot log in
- **Escalate to the database team** if the store is a database table
