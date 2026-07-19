# Network Diagnostics & Troubleshooting CLI

A lightweight command-line tool for diagnosing common network failures from the outside in: name resolution, ICMP reachability, TCP connection establishment, TLS negotiation and HTTP service response.

Checks run concurrently, use explicit timeouts where the underlying operation supports them, and produce either human-readable output or structured JSON. The tool is designed for repeatable Linux troubleshooting while remaining usable on Windows and macOS where the underlying commands are available.

## Features

- DNS lookup with resolved address reporting
- Cross-platform ping wrapper
- TCP port connectivity checks
- TLS handshake and certificate-expiry inspection
- HTTP/HTTPS response checks
- Concurrent execution with per-check timing
- Text and JSON output
- Predictable exit codes for shell scripts and monitoring
- Unit tests using mocks, so tests do not depend on internet access
- Troubleshooting playbook explaining how to interpret combinations of failures

## Installation

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install -e .
```

## Usage

Run the standard diagnostic set:

```bash
netdiag example.com --all
```

Choose individual checks:

```bash
netdiag example.com --dns --ping --tcp 443 --tls 443 --http
netdiag https://example.com/health --http --json
netdiag 192.0.2.10 --ping --tcp 22 --timeout 2
```

The Bash wrapper can also be used after installation:

```bash
./bash/netdiag example.com --all
```

## Example text output

```text
PASS dns       12.4 ms  resolved 2 unique address(es): 93.184.216.34, ...
PASS tcp:443   18.7 ms  connected to example.com:443
PASS tls:443   31.2 ms  TLSv1.3; certificate expires in 86 day(s)
PASS http     104.5 ms  HTTP 200 from https://example.com
```

## Exit codes

- `0`: every requested check passed
- `2`: one or more checks failed or were degraded
- `3`: invalid target or no checks selected

## Tests

```bash
python -m unittest discover -s tests -v
```

## Repository guide

- [`src/netdiag/checks.py`](src/netdiag/checks.py): testable diagnostic primitives
- [`src/netdiag/cli.py`](src/netdiag/cli.py): argument parsing, concurrent execution and exit codes
- [`src/netdiag/output.py`](src/netdiag/output.py): text and JSON renderers
- [`docs/troubleshooting-playbook.md`](docs/troubleshooting-playbook.md): symptom-to-cause reasoning guide
- [`bash/netdiag`](bash/netdiag): shell-friendly launcher

## Safety and interpretation

A failed ping does not prove a host is down because ICMP may be filtered. A successful TCP connection proves only that a connection was established to that address and port. The playbook treats checks as evidence to combine, not as isolated final answers.
