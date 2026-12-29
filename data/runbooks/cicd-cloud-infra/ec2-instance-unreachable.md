# EC2 Instance Unreachable

## Overview
An EC2 instance stops responding to network requests and SSH, even though the instance is running. Causes include a failed system status check, a network configuration change, or a host-level failure.

**Severity:** SEV2 for production instances, SEV3 otherwise
**Service:** Amazon EC2 instances

## Symptoms
- Health checks fail on the load balancer target group
- SSH and SSM sessions time out
- Instance state shows `running`, but a status check shows `impaired`

## Prerequisites
- AWS CLI access with EC2 read permissions
- Access to the instance's security groups and route tables

## Diagnosis
1. Check instance and system status checks:
   ```bash
   aws ec2 describe-instance-status --instance-ids <instance-id> \
     --query 'InstanceStatuses[0].{Instance:InstanceStatus.Status,System:SystemStatus.Status}'
   ```
2. Look at the console output for boot or kernel errors:
   ```bash
   aws ec2 get-console-output --instance-id <instance-id> --output text | tail -50
   ```
3. Check the security group and network ACL for the required ports:
   ```bash
   aws ec2 describe-instances --instance-ids <instance-id> --query 'Reservations[0].Instances[0].SecurityGroups'
   ```
4. Check the target group health and the reason:
   ```bash
   aws elbv2 describe-target-health --target-group-arn <target-group-arn>
   ```

## Remediation
- **Failed system status check:** stop and start the instance, which moves it to healthy hardware:
  ```bash
  aws ec2 stop-instances --instance-ids <instance-id>
  aws ec2 start-instances --instance-ids <instance-id>
  ```
  Note that the public IP changes unless an Elastic IP is attached. Instance store data is lost.
- **Security group changed:** restore the rule for the service port and SSM access.
- **Application not listening after boot:** check the service through the console or SSM.
- **Instance unrecoverable:** replace it from the launch template through the autoscaling group.

**Verify:**
```bash
aws ec2 describe-instance-status --instance-ids <instance-id> --query 'InstanceStatuses[0].InstanceStatus.Status'
```
The status should be `ok`, and the target should be `healthy`.

## Rollback
If a stop and start caused problems, restore the previous Elastic IP association or DNS record. Replacing an instance should keep the old one until the new one is confirmed healthy.

## Escalation
- **Owner:** the team that owns the instance
- **Page when:** a production instance is unreachable for more than 5 minutes
- **Escalate to the cloud provider** if the status check fails on the hardware
