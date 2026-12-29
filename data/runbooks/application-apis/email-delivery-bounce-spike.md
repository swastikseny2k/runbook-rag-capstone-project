# Email Delivery Bounce Rate Spike

## Overview
The rate of bounced or rejected transactional emails has risen above normal. High bounce rates can get the sending domain throttled or blocklisted, which affects password resets and order confirmations.

**Severity:** SEV2 if bounces exceed 5% or the domain is throttled, SEV3 otherwise
**Service:** Transactional email sending (Amazon SES, SendGrid, or equivalent)

## Symptoms
- Bounce or complaint rate on the provider dashboard is above threshold
- Users report not receiving password reset or order emails
- Provider sends a warning about sending reputation

## Prerequisites
- Access to the email provider's console or API
- Access to the application's email sending logs

## Diagnosis
1. Check bounce and complaint rates for the sending identity with the AWS CLI:
   ```bash
   aws sesv2 get-account --query 'SendingEnabled'
   aws cloudwatch get-metric-statistics --namespace AWS/SES --metric-name Reputation.BounceRate \
     --start-time $(date -u -d '-1 day' +%FT%TZ) --end-time $(date -u +%FT%TZ) --period 3600 --statistics Average
   ```
2. Check the most recent bounce reasons in the provider's event logs.
3. Check whether a recent change began sending to a stale or unverified list, such as an import or a migration.
4. Check for a suppression list that is no longer applied.

## Remediation
- **Stale address list:** remove hard-bounced addresses from the send list, and enable suppression:
  ```bash
  aws sesv2 put-account-suppression-attributes --suppressed-reasons BOUNCE COMPLAINT
  ```
- **Bad import or migration:** pause the send job until the list is validated.
- **Rate too high for reputation:** reduce the send rate for bulk jobs.
- **Invalid sender configuration:** fix the sender domain's DNS records (SPF, DKIM, DMARC) if the provider reports them as failing.

**Verify:**
```bash
aws cloudwatch get-metric-statistics --namespace AWS/SES --metric-name Reputation.BounceRate \
  --start-time $(date -u -d '-1 hour' +%FT%TZ) --end-time $(date -u +%FT%TZ) --period 900 --statistics Average
```
The bounce rate should fall below 2%.

## Rollback
Re-enable a send job only after the list is validated. Do not remove suppressions without the owner's approval, since that can cause repeated bounces that hurt reputation.

## Escalation
- **Owner:** the team that owns the email sending service
- **Page when:** the provider threatens to pause sending
- **Escalate to the marketing or data team** when the bad list came from an import
