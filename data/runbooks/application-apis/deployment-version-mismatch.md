# Service Version Mismatch During Deployment

## Overview
Two versions of a service are running at the same time, and they disagree on a message format, schema, or API contract. Requests that cross versions fail, and the failures stop only when the rollout finishes or is rolled back.

**Severity:** SEV2 if user requests fail during the rollout, SEV3 otherwise
**Service:** Any service with multiple consumers or a shared schema

## Symptoms
- Errors start during a rollout and end when it completes
- Logs show `unknown field`, `unsupported version`, or deserialization errors
- Errors occur only on requests routed between old and new pods

## Prerequisites
- `kubectl` access to the namespace
- Knowledge of the shared contract, such as a protobuf or JSON schema

## Diagnosis
1. Check which versions are running:
   ```bash
   kubectl -n <namespace> get pods -l app=<service> -o custom-columns=NAME:.metadata.name,IMAGE:.spec.containers[0].image
   ```
2. Check rollout progress:
   ```bash
   kubectl -n <namespace> rollout status deployment/<service>
   ```
3. Find the error that appears only with mixed versions:
   ```bash
   kubectl -n <namespace> logs deploy/<service> --since=15m | grep -Ei 'unknown field|unsupported|deserial' | sort | uniq -c | head
   ```
4. Compare the contract between the two image versions.

## Remediation
- **Breaking contract change in one release:** pause the rollout and roll back to the old version:
  ```bash
  kubectl -n <namespace> rollout undo deployment/<service>
  ```
- **Change was planned:** use an expand-and-contract approach. Release a version that accepts both formats first, then switch producers, then remove the old format.
- **Consumers ahead of producers:** deploy producers before consumers, or accept unknown fields.

**Verify:**
```bash
kubectl -n <namespace> rollout status deployment/<service>
kubectl -n <namespace> logs deploy/<service> --since=5m | grep -cE 'unknown field|unsupported'
```
The count should be zero after the rollout completes.

## Rollback
Roll forward with an expand-and-contract release once the old and new contracts are both supported. Do not switch the contract on all instances at once.

## Escalation
- **Owner:** the service's owning team and the teams that consume its contract
- **Page when:** user requests fail during a rollout for more than 5 minutes
- **Escalate to the consumer teams** when their service is also failing
