from __future__ import annotations

import argparse
import sys
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed

from .checks import check_dns, check_http, check_ping, check_tcp, check_tls
from .models import CheckResult
from .output import render_json, render_text
from .target import Target, parse_target

Check = tuple[int, Callable[[], CheckResult]]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="netdiag",
        description="Run concurrent DNS, ping, TCP, TLS and HTTP diagnostics.",
    )
    parser.add_argument("target", help="hostname, IP address or URL")
    parser.add_argument("--all", action="store_true", help="run DNS, ping, TCP 443, TLS 443 and HTTP")
    parser.add_argument("--dns", action="store_true", help="resolve the target hostname")
    parser.add_argument("--ping", action="store_true", help="send one ICMP echo request")
    parser.add_argument("--tcp", type=int, action="append", metavar="PORT", help="test a TCP port; repeatable")
    parser.add_argument("--tls", type=int, action="append", metavar="PORT", help="perform a TLS handshake; repeatable")
    parser.add_argument("--http", action="store_true", help="request the target URL")
    parser.add_argument("--timeout", type=float, default=3.0, help="per-check timeout in seconds")
    parser.add_argument("--json", action="store_true", help="emit structured JSON")
    return parser


def _validate_port(port: int) -> int:
    if not 1 <= port <= 65535:
        raise ValueError(f"port must be between 1 and 65535, got {port}")
    return port


def build_checks(target: Target, args: argparse.Namespace) -> list[Check]:
    dns = args.dns or args.all
    ping = args.ping or args.all
    http = args.http or args.all
    tcp_ports = list(args.tcp or [])
    tls_ports = list(args.tls or [])
    if args.all:
        tcp_ports.append(443)
        tls_ports.append(443)

    checks: list[Check] = []
    order = 0
    if dns:
        checks.append((order, lambda: check_dns(target.host, args.timeout)))
        order += 1
    if ping:
        checks.append((order, lambda: check_ping(target.host, args.timeout)))
        order += 1
    for port in dict.fromkeys(_validate_port(port) for port in tcp_ports):
        checks.append((order, lambda port=port: check_tcp(target.host, port, args.timeout)))
        order += 1
    for port in dict.fromkeys(_validate_port(port) for port in tls_ports):
        checks.append((order, lambda port=port: check_tls(target.host, port, args.timeout)))
        order += 1
    if http:
        checks.append((order, lambda: check_http(target.url, args.timeout)))
    return checks


def execute(checks: list[Check]) -> list[CheckResult]:
    ordered_results: list[tuple[int, CheckResult]] = []
    with ThreadPoolExecutor(max_workers=min(8, len(checks))) as executor:
        future_to_order = {executor.submit(check): order for order, check in checks}
        for future in as_completed(future_to_order):
            ordered_results.append((future_to_order[future], future.result()))
    ordered_results.sort(key=lambda item: item[0])
    return [result for _, result in ordered_results]


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.timeout <= 0:
        print("error: --timeout must be greater than zero", file=sys.stderr)
        return 3

    try:
        target = parse_target(args.target)
        checks = build_checks(target, args)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 3

    if not checks:
        print("error: choose at least one check or use --all", file=sys.stderr)
        return 3

    results = execute(checks)
    print(render_json(target.original, results) if args.json else render_text(results))
    return 0 if all(result.success for result in results) else 2


if __name__ == "__main__":
    raise SystemExit(main())
