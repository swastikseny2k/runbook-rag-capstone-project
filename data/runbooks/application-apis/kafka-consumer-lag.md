# Kafka Consumer Group Lag Growing

## Overview
A Kafka consumer group is falling behind the topic's producers. Messages are processed later and later, and downstream data goes stale.

**Severity:** SEV2 when lag affects user-facing data, SEV3 for analytics
**Service:** Kafka consumers

## Symptoms
- Consumer lag metric increasing over time
- Downstream data is minutes or hours behind
- Consumer pods are running but processing slowly, or not at all

## Prerequisites
- Access to the Kafka cluster (with the `kafka-consumer-groups` tool or an admin client)
- Access to the consumer service's logs and metrics

## Diagnosis
1. Describe the consumer group and check lag per partition:
   ```bash
   kafka-consumer-groups.sh --bootstrap-server <broker>:9092 --describe --group <group-name>
   ```
2. Check whether all consumers are members of the group:
   ```bash
   kafka-consumer-groups.sh --bootstrap-server <broker>:9092 --describe --group <group-name> --members --verbose
   ```
3. Look for rebalance loops in consumer logs:
   ```bash
   kubectl -n <namespace> logs deploy/<consumer> --since=30m | grep -Ei 'rebalance|revoked|poll timeout' | tail -20
   ```
4. Check whether the consumer's processing time is the bottleneck, using its own latency metrics.

## Remediation
- **Too few consumers for the partition count:** scale out, up to the number of partitions:
  ```bash
  kubectl -n <namespace> scale deployment/<consumer> --replicas=<partition-count>
  ```
- **Rebalance loop from slow processing:** raise `max.poll.interval.ms` or reduce the batch size per poll, then restart the consumers.
- **Slow processing on a specific downstream call:** fix or cache that dependency.
- **Poison message blocking a partition:** move it to a dead-letter topic, after confirming the owner agrees. Do not reset offsets without review.

**Verify:**
```bash
kafka-consumer-groups.sh --bootstrap-server <broker>:9092 --describe --group <group-name>
```
The lag should fall steadily toward zero.

## Rollback
If a consumer change caused duplicates or skipped messages, restore the previous consumer version. Offset resets should only happen with the owning team's approval, because they can replay or skip large amounts of data.

## Escalation
- **Owner:** the team that owns the consumer
- **Page when:** lag exceeds 30 minutes for a user-facing topic
- **Escalate to the platform team** when the Kafka brokers are the bottleneck
