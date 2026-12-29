# SQS Dead-Letter Queue Buildup

## Overview
Messages are landing in a dead-letter queue (DLQ) after repeated processing failures. Work is not being completed, and the DLQ will eventually hit its retention limit and lose messages.

**Severity:** SEV2 if the queue carries orders or payments, SEV3 otherwise
**Service:** Amazon SQS and its consumers

## Symptoms
- DLQ `ApproximateNumberOfMessagesVisible` is rising
- Consumer logs show repeated exceptions on the same message type
- Downstream results are missing for affected records

## Prerequisites
- AWS CLI access with SQS permissions
- Access to the consumer's logs

## Diagnosis
1. Check the DLQ depth and the main queue depth:
   ```bash
   aws sqs get-queue-attributes --queue-url <dlq-url> --attribute-names ApproximateNumberOfMessages
   aws sqs get-queue-attributes --queue-url <queue-url> --attribute-names ApproximateNumberOfMessages
   ```
2. Sample a few messages without deleting them. Use a short visibility timeout so they return to the queue:
   ```bash
   aws sqs receive-message --queue-url <dlq-url> --max-number-of-messages 3 --visibility-timeout 5 --attribute-names All
   ```
3. Find the exception in consumer logs for the same message ID:
   ```bash
   kubectl -n <namespace> logs deploy/<consumer> --since=1h | grep -i '<message-id>' | head
   ```
4. Check the redrive policy, which controls how many failures move a message to the DLQ:
   ```bash
   aws sqs get-queue-attributes --queue-url <queue-url> --attribute-names RedrivePolicy
   ```

## Remediation
- **Bug in the consumer fixed by a deploy:** deploy the fix, then redrive the DLQ back to the main queue. Start with a small batch:
  ```bash
  aws sqs start-message-move-task --source-arn <dlq-arn> --destination-arn <queue-arn> --max-number-of-messages-per-second 50
  ```
- **Invalid messages that will never succeed:** keep them in the DLQ for review, and document the decision. Do not delete them without the owner's approval.
- **Transient downstream failure:** redrive once the dependency is back.

**Verify:**
```bash
aws sqs get-queue-attributes --queue-url <dlq-url> --attribute-names ApproximateNumberOfMessages
```
The DLQ depth should fall, and the consumer should show successful processing.

## Rollback
Redrive moves messages back to the source queue. If a redrive reprocessed messages that were already handled, check for duplicates with the consumer's idempotency keys, and fix any duplicate effects.

## Escalation
- **Owner:** the team that owns the consumer
- **Page when:** the DLQ holds order or payment messages and is growing
- **Escalate to the owners of the downstream system** before redriving messages that affect their data
