from __future__ import annotations

import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from netdiag.cli import main
from netdiag.models import CheckResult


class CliTests(unittest.TestCase):
    def test_requires_a_check(self) -> None:
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            code = main(["example.com"])
        self.assertEqual(code, 3)
        self.assertIn("choose at least one check", stderr.getvalue())

    @patch("netdiag.cli.execute")
    def test_success_exit_code_and_json(self, execute) -> None:
        execute.return_value = [CheckResult("dns", True, "ok", 1.2, {})]
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code = main(["example.com", "--dns", "--json"])
        self.assertEqual(code, 0)
        self.assertIn('"success": true', stdout.getvalue())

    @patch("netdiag.cli.execute")
    def test_failed_check_returns_two(self, execute) -> None:
        execute.return_value = [CheckResult("tcp:443", False, "refused", 2.0, {})]
        with redirect_stdout(io.StringIO()):
            code = main(["example.com", "--tcp", "443"])
        self.assertEqual(code, 2)

    def test_invalid_port_returns_three(self) -> None:
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            code = main(["example.com", "--tcp", "70000"])
        self.assertEqual(code, 3)
        self.assertIn("port must be between", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
