# Auto Scaling Group Instance Launch Failure

## Overview
An Auto Scaling group keeps trying to launch instances, but each launch fails. Capacity stays below the desired count, and the group may pause scaling after repeated failures.

**Severity:** SEV2 when production capacity is short, SEV3 otherwise
**Service:** Amazon EC2 Auto Scaling

## Symptoms
- Desired capacity is higher than running instances
- Scaling activity history shows failed launches
- Errors such as `InsufficientInstanceCapacity`, `VcpuLimitExceeded`, or an invalid AMI

## Prerequisites
- AWS CLI access with Auto Scaling read permissions
- Access to the launch template or launch configuration

## Diagnosis
1. Check the group's recent scaling activities and the reason for failure:
   ```bash
   aws autoscaling describe-scaling-activities --auto-scaling-group-name <asg-name> --max-items 10 \
     --query 'Activities[].{Time:StartTime,Status:StatusCode,Message:StatusMessage}'
   ```
2. Check the launch template version in use:
   ```bash
   aws autoscaling describe-auto-scaling-groups --auto-scaling-group-names <asg-name> \
     --query 'AutoScalingGroups[0].LaunchTemplate'
   ```
3. Confirm the AMI still exists and is available:
   ```bash
   aws ec2 describe-images --image-ids <ami-id> --query 'Images[0].State'
   ```
4. Check the account's vCPU quota for the instance family:
   ```bash
   aws service-quotas get-service-quota --service-code ec2 --quota-code L-1216C47A
   ```

## Remediation
- **Capacity unavailable for the instance type:** add a second instance type to the group's mixed-instances policy, or use another availability zone.
- **Quota reached:** request a quota increase, and reduce desired capacity of lower-priority groups in the meantime.
- **AMI deregistered:** point the launch template to a current AMI, and create a new template version:
  ```bash
  aws ec2 create-launch-template-version --launch-template-id <lt-id> --source-version <version> \
    --launch-template-data '{"ImageId":"<new-ami-id>"}'
  aws autoscaling update-auto-scaling-group --auto-scaling-group-name <asg-name> --launch-template LaunchTemplateId=<lt-id>,Version='$Latest'
  ```
- **Resume a suspended group:**
  ```bash
  aws autoscaling resume-processes --auto-scaling-group-name <asg-name>
  ```

**Verify:**
```bash
aws autoscaling describe-auto-scaling-groups --auto-scaling-group-names <asg-name> \
  --query 'AutoScalingGroups[0].Instances[].LifecycleState'
```
Instances should reach `InService`, and the count should match desired capacity.

## Rollback
Point the group back to the previous launch template version if the new AMI causes health check failures:
```bash
aws autoscaling update-auto-scaling-group --auto-scaling-group-name <asg-name> --launch-template LaunchTemplateId=<lt-id>,Version=<previous-version>
```

## Escalation
- **Owner:** the team that owns the group
- **Page when:** production capacity is below 75% of desired for more than 10 minutes
- **Escalate to the cloud account owner** for quota or capacity issues
