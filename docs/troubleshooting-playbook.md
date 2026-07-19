# Network troubleshooting playbook

Use the checks as layers of evidence rather than treating one failure as proof of a specific root cause.

## 1. DNS fails

Likely areas:

- misspelled or unregistered hostname
- unreachable or misconfigured resolver
- split-horizon DNS mismatch
- temporary resolver timeout

Next actions:

- query a known hostname to distinguish target-specific from resolver-wide failure
- inspect `/etc/resolv.conf` or the system resolver configuration
- compare results from the expected corporate/VPN resolver and a public resolver where policy permits

## 2. DNS passes, ping fails

This can be normal. Many hosts and firewalls drop ICMP while allowing application traffic. Continue with TCP and HTTP before concluding that the host is unavailable.

## 3. TCP fails

Possible causes:

- service not listening
- host or network firewall rejecting/dropping the port
- wrong address family or route
- load balancer/backend health issue

A fast `connection refused` usually means the destination was reached but nothing accepted the port. A timeout more often points to packet filtering, routing or a non-responsive destination.

## 4. TCP passes, TLS fails

Investigate:

- certificate hostname mismatch or expiry
- unsupported protocol/cipher combination
- TLS interception or proxy policy
- connecting to a non-TLS service on that port

## 5. TLS passes, HTTP fails

The network path and secure session are working. Focus on the application layer: authentication, routing, virtual-host configuration, upstream health, redirects or server-side errors.

## Scripted use

JSON output can be consumed by another process:

```bash
netdiag example.com --all --json > result.json
case $? in
  0) echo "all checks passed" ;;
  2) echo "one or more checks failed" ;;
  3) echo "invalid invocation" ;;
esac
```
