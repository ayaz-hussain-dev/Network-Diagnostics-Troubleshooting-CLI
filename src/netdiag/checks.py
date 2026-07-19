from __future__ import annotations

import datetime as dt
import json
import platform
import socket
import ssl
import subprocess
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from typing import Any

from .models import CheckResult


def _measure(name: str, operation: Callable[[], tuple[bool, str, dict[str, Any]]]) -> CheckResult:
    started = time.perf_counter()
    try:
        success, message, details = operation()
    except Exception as exc:  # defensive boundary for a diagnostic CLI
        success = False
        message = f"{type(exc).__name__}: {exc}"
        details = {}
    duration_ms = (time.perf_counter() - started) * 1000.0
    return CheckResult(name, success, message, round(duration_ms, 2), details)


def check_dns(host: str, timeout: float) -> CheckResult:
    del timeout  # getaddrinfo has no portable per-call timeout

    def operation() -> tuple[bool, str, dict[str, Any]]:
        records = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
        addresses = sorted({record[4][0] for record in records})
        if not addresses:
            return False, "resolver returned no addresses", {}
        message = f"resolved {len(addresses)} unique address(es): {', '.join(addresses)}"
        return True, message, {"addresses": addresses}

    return _measure("dns", operation)


def _ping_command(host: str, timeout: float) -> list[str]:
    system = platform.system().lower()
    if system == "windows":
        return ["ping", "-n", "1", "-w", str(max(1, int(timeout * 1000))), host]
    if system == "darwin":
        return ["ping", "-c", "1", "-W", str(max(1000, int(timeout * 1000))), host]
    return ["ping", "-c", "1", "-W", str(max(1, int(timeout))), host]


def check_ping(host: str, timeout: float) -> CheckResult:
    def operation() -> tuple[bool, str, dict[str, Any]]:
        command = _ping_command(host, timeout)
        try:
            completed = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=timeout + 1.0,
                check=False,
            )
        except FileNotFoundError:
            return False, "ping executable is not installed", {"command": command}
        except subprocess.TimeoutExpired:
            return False, f"ping timed out after {timeout:.1f}s", {"command": command}

        output = (completed.stdout or completed.stderr).strip()
        if completed.returncode == 0:
            return True, "ICMP echo reply received", {"command": command, "output": output}
        return False, f"no ICMP reply (exit {completed.returncode})", {
            "command": command,
            "output": output,
        }

    return _measure("ping", operation)


def check_tcp(host: str, port: int, timeout: float) -> CheckResult:
    def operation() -> tuple[bool, str, dict[str, Any]]:
        with socket.create_connection((host, port), timeout=timeout) as connection:
            peer = connection.getpeername()
        return True, f"connected to {host}:{port}", {"peer": list(peer), "port": port}

    return _measure(f"tcp:{port}", operation)


def check_tls(host: str, port: int, timeout: float) -> CheckResult:
    def operation() -> tuple[bool, str, dict[str, Any]]:
        context = ssl.create_default_context()
        with socket.create_connection((host, port), timeout=timeout) as raw_socket:
            with context.wrap_socket(raw_socket, server_hostname=host) as tls_socket:
                certificate = tls_socket.getpeercert()
                protocol = tls_socket.version() or "unknown"
                cipher = tls_socket.cipher()

        expiry_text = certificate.get("notAfter")
        details: dict[str, Any] = {
            "protocol": protocol,
            "cipher": cipher[0] if cipher else None,
            "port": port,
        }
        if not expiry_text:
            return True, f"{protocol}; peer certificate received", details

        expiry = dt.datetime.strptime(expiry_text, "%b %d %H:%M:%S %Y %Z").replace(tzinfo=dt.timezone.utc)
        remaining = expiry - dt.datetime.now(dt.timezone.utc)
        days = remaining.days
        details["certificate_expires_at"] = expiry.isoformat()
        details["days_remaining"] = days
        if remaining.total_seconds() <= 0:
            return False, f"{protocol}; certificate expired {abs(days)} day(s) ago", details
        if days < 14:
            return False, f"{protocol}; certificate expires in {days} day(s)", details
        return True, f"{protocol}; certificate expires in {days} day(s)", details

    return _measure(f"tls:{port}", operation)


def check_http(url: str, timeout: float) -> CheckResult:
    def operation() -> tuple[bool, str, dict[str, Any]]:
        request = urllib.request.Request(
            url,
            headers={"User-Agent": "netdiag/1.0"},
            method="GET",
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                status = int(response.status)
                final_url = response.geturl()
                content_type = response.headers.get("Content-Type")
                sample = response.read(256)
        except urllib.error.HTTPError as exc:
            return False, f"HTTP {exc.code} from {url}", {
                "status": exc.code,
                "reason": str(exc.reason),
                "url": exc.geturl(),
            }

        success = 200 <= status < 400
        message = f"HTTP {status} from {final_url}"
        details = {
            "status": status,
            "url": final_url,
            "content_type": content_type,
            "sample_bytes": len(sample),
        }
        return success, message, details

    return _measure("http", operation)


def result_to_json(result: CheckResult) -> str:
    return json.dumps(result.to_dict(), sort_keys=True)
