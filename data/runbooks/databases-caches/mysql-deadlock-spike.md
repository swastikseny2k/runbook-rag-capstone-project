# MySQL Deadlock Spike

## Overview
InnoDB is detecting deadlocks more often than normal. One transaction in each deadlock is rolled back, so writes fail intermittently.

**Severity:** SEV2 if user-facing writes fail, SEV3 for batch jobs
**Service:** MySQL primary and the applications writing to it

## Symptoms
- Application errors: `Deadlock found when trying to get lock; try restarting transaction` (error 1213)
- Rising rate of rolled-back transactions
- `Innodb_deadlocks` status counter increasing

## Prerequisites
- `mysql` client access with `PROCESS` privilege
- Permission to enable InnoDB deadlock logging if it is not already on

## Diagnosis
1. Read the latest deadlock details:
   ```bash
   mysql -h <host> -u <user> -p -e "SHOW ENGINE INNODB STATUS\G" | sed -n '/LATEST DETECTED DEADLOCK/,/WE ROLL BACK/p'
   ```
2. Check whether deadlock logging to the error log is on:
   ```bash
   mysql -h <host> -u <user> -p -e "SHOW VARIABLES LIKE 'innodb_print_all_deadlocks';"
   ```
3. Enable it if needed, so every deadlock is logged:
   ```bash
   mysql -h <host> -u <user> -p -e "SET GLOBAL innodb_print_all_deadlocks = ON;"
   ```
4. Check current lock waits:
   ```bash
   mysql -h <host> -u <user> -p -e "SELECT * FROM performance_schema.data_lock_waits\G" | head -60
   ```

## Remediation
- **Inconsistent lock order in code:** update the transactions so they touch rows in the same order. Deploy the change.
- **Long transactions holding locks:** commit in smaller batches.
- **Missing index causing range locks:** add the index that the `WHERE` clause needs, so InnoDB locks fewer rows.
- **Application retries:** retry error 1213 with a short backoff. Keep this in place after the code fix.

**Verify:**
```bash
mysql -h <host> -u <user> -p -e "SHOW GLOBAL STATUS LIKE 'Innodb_deadlocks';"
```
Check again after 15 minutes. The counter should grow at a normal rate.

## Rollback
Turn off deadlock logging if it fills the error log:
```bash
mysql -h <host> -u <user> -p -e "SET GLOBAL innodb_print_all_deadlocks = OFF;"
```
Redeploy the previous version if the code change causes new errors.

## Escalation
- **Owner:** the application team that owns the failing transactions
- **Page when:** deadlocks cause user-facing failures above 1% of writes
- **Escalate to the database team when:** the cause is a schema or index change
