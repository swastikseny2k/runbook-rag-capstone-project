# MySQL Too Many Connections

## Overview
MySQL has reached `max_connections`, so new clients are refused with `Too many connections`. Applications cannot connect until connections free up.

**Severity:** SEV1 for production outages
**Service:** MySQL primary

## Symptoms
- Application errors: `ERROR 1040 (HY000): Too many connections`
- Connection count at or near `max_connections`
- Many sessions in `Sleep` state with long `Time` values

## Prerequisites
- `mysql` access with `PROCESS` privilege (to see all sessions)
- Permission to kill sessions after approval

## Diagnosis
1. Compare current and maximum connections:
   ```bash
   mysql -h <host> -u <user> -p -e "SHOW GLOBAL STATUS LIKE 'Threads_connected'; SHOW VARIABLES LIKE 'max_connections';"
   ```
2. Group sessions by user and host:
   ```bash
   mysql -h <host> -u <user> -p -e "SELECT user, SUBSTRING_INDEX(host,':',1) AS client, COUNT(*) AS conns FROM information_schema.processlist GROUP BY user, client ORDER BY conns DESC;"
   ```
3. Find long idle sessions:
   ```bash
   mysql -h <host> -u <user> -p -e "SELECT id, user, host, time, command FROM information_schema.processlist WHERE command = 'Sleep' AND time > 600 ORDER BY time DESC LIMIT 20;"
   ```

## Remediation
- **Idle sessions from one client:** kill the oldest idle sessions, after approval:
  ```bash
  mysql -h <host> -u <user> -p -e "KILL <id>;"
  ```
- **Application pool too large:** reduce the pool size per instance, or route through a proxy such as ProxySQL.
- **Limit idle time going forward:**
  ```bash
  mysql -h <host> -u admin -p -e "SET GLOBAL wait_timeout = 300; SET GLOBAL interactive_timeout = 300;"
  ```
- **Temporary headroom:** raise the limit if the host has memory for it:
  ```bash
  mysql -h <host> -u admin -p -e "SET GLOBAL max_connections = 800;"
  ```

**Verify:**
```bash
mysql -h <host> -u <user> -p -e "SHOW GLOBAL STATUS LIKE 'Threads_connected';"
```
The count should stay below 80% of `max_connections`, and the application should connect successfully.

## Rollback
Restore the previous limits once the incident is over:
```bash
mysql -h <host> -u admin -p -e "SET GLOBAL max_connections = <previous-value>;"
```
Persist any permanent changes in the server configuration file, since `SET GLOBAL` does not survive a restart.

## Escalation
- **Owner:** database team, with the application team for pool configuration
- **Page when:** clients are refused connections for more than 2 minutes
- **Escalate to the incident commander when:** the server is out of memory from the higher connection limit
