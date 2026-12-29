# Payment API Timeouts

## Overview
Calls to the payment provider are timing out, so checkouts fail or hang. A timeout does not always mean the payment failed, so duplicate charges and orphaned orders are a real risk.

**Severity:** SEV1 for checkout failures
**Service:** Payment processing integration

## Symptoms
- Checkout shows errors or spins for a long time
- Logs show timeouts on the payment provider's endpoints
- Payment provider status page shows degraded performance

## Prerequisites
- Access to payment service logs and the provider's dashboard
- Approval from the payments owner before any retry or manual action

## Diagnosis
1. Check the provider's status page:
   ```bash
   curl -s https://<provider-status-page>/api/v2/status.json | python3 -c 'import sys,json;print(json.load(sys.stdin)["status"])'
   ```
2. Count payment timeouts and failures in our logs:
   ```bash
   kubectl -n <namespace> logs deploy/payments --since=15m | grep -Ei 'timeout|payment.*(failed|error)' | sed -E 's/[0-9]{6,}/<id>/g' | sort | uniq -c | sort -rn | head
   ```
3. Check for orders stuck in a pending state, which indicates timeouts after the charge request:
   ```bash
   psql "$ORDERS_DB_URL" -c "SELECT count(*) FROM orders WHERE status = 'payment_pending' AND created_at < now() - interval '10 minutes';"
   ```
4. Check our outbound connection pool and timeout settings.

## Remediation
- **Provider degraded:** follow the provider's guidance, and show users a clear "try again" message rather than retrying automatically.
- **Our pool exhausted:** increase the pool size or fix connection leaks, then restart the service.
- **Pending orders:** reconcile them against the provider's records, using idempotency keys. Do not charge again without reconciling first.
- **Reduce load:** temporarily disable non-essential background calls to the provider.

**Verify:**
```bash
psql "$ORDERS_DB_URL" -c "SELECT count(*) FROM orders WHERE status = 'payment_pending' AND created_at < now() - interval '10 minutes';"
```
The count should fall to zero after reconciliation, and checkout success should return to baseline.

## Rollback
Restore the previous timeout and pool settings if the change caused new errors. Keep reconciliation records for finance review.

## Escalation
- **Owner:** the payments team
- **Page immediately:** checkout is failing for customers
- **Escalate to finance** if duplicate charges are suspected
