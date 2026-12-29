# TLS Certificate Expiring or Expired

## Overview
A TLS certificate on a host or load balancer is close to expiry or has expired. Clients reject the connection with certificate errors, and browsers show security warnings.

**Severity:** SEV1 if expired on a customer-facing endpoint, SEV3 if expiring within 14 days
**Service:** Web servers, load balancers, and internal services using TLS

## Symptoms
- Clients report `certificate has expired` or `unable to verify the first certificate`
- Monitoring alerts on days-to-expiry below threshold
- Health checks fail TLS handshake

## Prerequisites
- Shell access to the host, or console access to the load balancer
- Access to the certificate authority or certificate manager

## Diagnosis
1. Check the certificate served by the endpoint:
   ```bash
   echo | openssl s_client -connect <host>:443 -servername <host> 2>/dev/null | openssl x509 -noout -subject -issuer -enddate
   ```
2. Check a certificate file on the host:
   ```bash
   sudo openssl x509 -in /etc/ssl/certs/<cert>.pem -noout -enddate -subject
   ```
3. Check the certificate chain is complete:
   ```bash
   echo | openssl s_client -connect <host>:443 -servername <host> -showcerts 2>/dev/null | grep -c 'BEGIN CERTIFICATE'
   ```
4. Find which other hosts have the same certificate:
   ```bash
   sudo grep -rl 'BEGIN CERTIFICATE' /etc/nginx /etc/ssl 2>/dev/null | head
   ```

## Remediation
- **Automated renewal failing:** run it manually and read the error:
  ```bash
  sudo certbot renew --dry-run
  sudo certbot renew
  ```
- **Renewed certificate not loaded:** reload the web server:
  ```bash
  sudo nginx -t && sudo systemctl reload nginx
  ```
- **Incomplete chain:** install the intermediate certificate with the leaf certificate, then reload.
- **Expired and no automation:** request a new certificate from the CA, install it, and reload. Do this for all hosts sharing the certificate.

**Verify:**
```bash
echo | openssl s_client -connect <host>:443 -servername <host> 2>/dev/null | openssl x509 -noout -enddate
```
The expiry date should be at least 30 days in the future, and the chain should verify.

## Rollback
Keep the previous certificate and key until the new one is confirmed. Restore them and reload if the new certificate breaks clients:
```bash
sudo cp /root/certs-backup/<cert>.pem /etc/ssl/certs/<cert>.pem
sudo systemctl reload nginx
```

## Escalation
- **Owner:** the team that owns the endpoint, with the security team for CA issues
- **Page when:** a customer-facing certificate has expired
- **Escalate to the certificate platform team** when automated renewal has failed across hosts
