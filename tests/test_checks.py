from __future__ import annotations

import io
import socket
import ssl
import unittest
from unittest.mock import MagicMock, patch

from netdiag.checks import check_dns, check_http, check_tcp


class FakeResponse:
    status = 200
    headers = {"Content-Type": "text/plain"}

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def geturl(self) -> str:
        return "https://example.com/"

    def read(self, size: int = -1) -> bytes:
        del size
        return b"ok"


class CheckTests(unittest.TestCase):
    @patch("netdiag.checks.socket.getaddrinfo")
    def test_dns_reports_unique_addresses(self, getaddrinfo: MagicMock) -> None:
        getaddrinfo.return_value = [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("192.0.2.1", 0)),
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("192.0.2.1", 0)),
            (socket.AF_INET6, socket.SOCK_STREAM, 6, "", ("2001:db8::1", 0, 0, 0)),
        ]
        result = check_dns("example.com", 1.0)
        self.assertTrue(result.success)
        self.assertEqual(result.details["addresses"], ["192.0.2.1", "2001:db8::1"])

    @patch("netdiag.checks.socket.create_connection")
    def test_tcp_failure_is_captured(self, create_connection: MagicMock) -> None:
        create_connection.side_effect = TimeoutError("timed out")
        result = check_tcp("example.com", 443, 1.0)
        self.assertFalse(result.success)
        self.assertIn("timed out", result.message)

    @patch("netdiag.checks.urllib.request.urlopen", return_value=FakeResponse())
    def test_http_success(self, urlopen: MagicMock) -> None:
        result = check_http("https://example.com", 1.0)
        self.assertTrue(result.success)
        self.assertEqual(result.details["status"], 200)
        urlopen.assert_called_once()


if __name__ == "__main__":
    unittest.main()
