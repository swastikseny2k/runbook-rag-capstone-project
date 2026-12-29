# Build Artifact Upload Failure

## Overview
A CI job cannot upload its build artifact to the artifact store (for example S3, a package registry, or GitHub Actions artifacts). The build passes, but downstream deploys have no artifact to use.

**Severity:** SEV3, SEV2 if a production release is waiting on the artifact
**Service:** CI artifact storage and package registries

## Symptoms
- Upload step fails with `403`, `413 Request Entity Too Large`, or a connection timeout
- Downstream deploy jobs fail to find the artifact
- Artifact storage shows no new objects for the build

## Prerequisites
- Access to the CI logs and the artifact store
- Permission to view storage usage and quotas

## Diagnosis
1. Read the failing upload step's error:
   ```bash
   gh run view <run-id> --repo <org>/<repo> --log-failed | grep -Ei 'upload|403|413|timeout|quota' | head -20
   ```
2. Check the artifact size:
   ```bash
   ls -lh dist/ build/ 2>/dev/null
   ```
3. Check permissions on the artifact bucket or registry for the CI identity:
   ```bash
   aws sts get-caller-identity
   aws s3api head-bucket --bucket <artifact-bucket>
   ```
4. Check storage quota or lifecycle rules, if the store is full.

## Remediation
- **Permission denied:** update the CI identity's policy to allow `s3:PutObject` on the artifact prefix, through infrastructure as code.
- **Artifact too large:** reduce it by removing debug symbols or unneeded assets, or switch to multipart upload.
- **Timeout:** retry the upload step with backoff. If it fails again, check network egress from the runner.
- **Quota reached:** apply or extend the lifecycle rule to delete old artifacts.
- **Re-run the upload and downstream jobs:**
  ```bash
  gh run rerun <run-id> --failed --repo <org>/<repo>
  ```

**Verify:**
```bash
aws s3 ls s3://<artifact-bucket>/<prefix>/<build-id>/
```
The artifact should be listed.

## Rollback
If the new lifecycle rule removed artifacts that releases still need, restore them from the bucket's version history and fix the retention period.

## Escalation
- **Owner:** the platform or developer productivity team
- **Page when:** a production release is blocked by a missing artifact
- **Escalate to the storage owner** if the quota must be raised
