# Webhook Delivery Failure

## Overview
Webhooks from a source system (GitHub, a payment provider, or an internal service) are failing to reach the receiver. Events are dropped or retried until they expire, so downstream systems fall out of sync.

**Severity:** SEV2 for payment or order events, SEV3 for CI or notifications
**Service:** Webhook receiver endpoint and the sending system

## Symptoms
- The sender's delivery log shows `failed` with a 4xx or 5xx response, or a timeout
- The receiver shows no requests from the sender
- Downstream data is missing events from the last hours

## Prerequisites
- Access to the sender's webhook delivery settings
- Access to the receiver's logs and endpoint configuration

## Diagnosis
1. Check the sender's recent deliveries, including the response code and error. For GitHub, use:
   ```bash
   gh api repos/<org>/<repo>/hooks --jq '.[] | {id, active, last_response}'
   ```
2. Test the endpoint directly:
   ```bash
   curl -s -o /dev/null -w '%{http_code}\n' -X POST https://<receiver-host>/webhooks/<path> -H 'Content-Type: application/json' -d '{}'
   ```
3. Check receiver logs for the requests:
   ```bash
   kubectl -n <namespace> logs deploy/<receiver> --since=2h | grep -i webhook | tail -50
   ```
4. Check signature verification failures, which return 401 or 403 after a secret rotation.

## Remediation
- **Receiver returns 5xx:** fix the receiver. Roll back if a recent release caused it.
- **Signature mismatch after secret rotation:** update the receiver's secret to match the sender:
  ```bash
  kubectl -n <namespace> create secret generic webhook-secret --from-literal=secret="$NEW_SECRET" --dry-run=client -o yaml | kubectl apply -f -
  ```
- **Endpoint unreachable:** check DNS, the load balancer, and the security group for the receiver.
- **Replay missed events:** use the sender's redelivery feature for the failed deliveries, after the receiver is fixed. Make sure the receiver handles duplicates.

**Verify:**
```bash
gh api repos/<org>/<repo>/hooks/<hook-id>/deliveries --jq '.[0] | {status, status_code}'
```
The latest delivery should show a 2xx status.

## Rollback
If the receiver fix caused new failures, roll back the receiver deployment. Remove any temporary allow rule once the endpoint is confirmed reachable.

## Escalation
- **Owner:** the team that owns the receiver
- **Page when:** payment or order events are not being received for more than 15 minutes
- **Escalate to the sending system's owner** if the sender stopped delivering
