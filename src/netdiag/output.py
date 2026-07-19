from __future__ import annotations

import json
from collections.abc import Sequence

from .models import CheckResult


def render_text(results: Sequence[CheckResult]) -> str:
    if not results:
        return ""
    width = max(len(result.name) for result in results)
    lines = []
    for result in results:
        status = "PASS" if result.success else "FAIL"
        lines.append(
            f"{status:<4} {result.name:<{width}} {result.duration_ms:>8.2f} ms  {result.message}"
        )
    return "\n".join(lines)


def render_json(target: str, results: Sequence[CheckResult]) -> str:
    payload = {
        "target": target,
        "success": all(result.success for result in results),
        "results": [result.to_dict() for result in results],
    }
    return json.dumps(payload, indent=2, sort_keys=True)
