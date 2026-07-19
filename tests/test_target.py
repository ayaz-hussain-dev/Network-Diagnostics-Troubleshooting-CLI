from __future__ import annotations

import unittest

from netdiag.target import parse_target


class TargetTests(unittest.TestCase):
    def test_plain_hostname_defaults_to_https(self) -> None:
        target = parse_target("example.com")
        self.assertEqual(target.host, "example.com")
        self.assertEqual(target.url, "https://example.com")

    def test_url_preserves_path(self) -> None:
        target = parse_target("https://example.com/health")
        self.assertEqual(target.host, "example.com")
        self.assertEqual(target.url, "https://example.com/health")

    def test_ip_address_is_accepted(self) -> None:
        target = parse_target("192.0.2.10")
        self.assertEqual(target.host, "192.0.2.10")

    def test_ipv6_address_is_bracketed_in_url(self) -> None:
        target = parse_target("2001:db8::1")
        self.assertEqual(target.host, "2001:db8::1")
        self.assertEqual(target.url, "https://[2001:db8::1]")

    def test_invalid_hostname_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            parse_target("bad host name")


if __name__ == "__main__":
    unittest.main()
