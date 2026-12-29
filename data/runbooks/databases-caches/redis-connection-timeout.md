# Redis Connection Timeout

## Overview
Clients cannot connect to Redis, or connections time out after a delay. The cause can be connection limits, network problems, or a stalled event loop on the server.

**Severity:** SEV1 if the cache is required for authentication or checkout, SEV2 otherwise
**Service:** Redis instance and its clients

## Symptoms
- Client errors: `Timeout connecting to server`, `ECONNREFUSED`, or `ERR max number of clients reached`
- Latency spikes on Redis commands
- Application instances failing health checks that depend on Redis

## Prerequisites
- `redis-cli` access to the instance
- Network access from a bastion or the application subnet
- Access to the Redis metrics dashboard

## Diagnosis
1. Test basic connectivity and latency:
   ```bash
   redis-cli -h <host> -p 6379 --latency -i 1
   redis-cli -h <host> PING
   ```
2. Check connection counts against the limit:
   ```bash
   redis-cli -h <host> INFO clients | grep -E 'connected_clients|blocked_clients|maxclients'
   redis-cli -h <host> CONFIG GET maxclients
   ```
3. Look for slow commands that stall the server:
   ```bash
   redis-cli -h <host> SLOWLOG GET 10
   ```
4. Check network reachability and security group rules from the client host:
   ```bash
   nc -zv <host> 6379
   ```

## Remediation
- **Connection limit reached:** find clients leaking connections (for example, creating a new client per request), fix the pool in the application, then restart the affected clients.
- **Slow commands blocking the server:** identify and stop the command (for example a `KEYS` or large `SMEMBERS` call), and move it to a non-blocking alternative such as `SCAN`.
- **Network or security group issue:** restore the rule that allows the application subnet on port 6379.
- **Server overloaded:** scale to a larger node or add replicas for reads.

**Verify:**
```bash
redis-cli -h <host> PING
redis-cli -h <host> INFO clients | grep connected_clients
```
`PING` should return `PONG` in under a millisecond, and the application health checks should pass.

## Rollback
If a security group change broke other clients, revert it to the previous rule set. Restore the previous application pool configuration if the change caused a regression.

## Escalation
- **Owner:** the team that owns the cache
- **Page when:** clients cannot reach Redis for more than 2 minutes in production
- **Escalate to network when:** the failure is between subnets and not inside the cluster
