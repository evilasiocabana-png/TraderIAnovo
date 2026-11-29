"""Read-only MT5 history boundary for dashboard reports."""

from __future__ import annotations

import os
from typing import Any


def read_dashboard_mt5_history(
    *, terminal_path: str | None = None, provider: Any = None
) -> dict[str, Any]:
    """Read the same sequence snapshot without exposing the provider to the UI."""
    reader = getattr(provider, "_external_mt5_read", None)
    if not callable(reader):
        from infrastructure.execution.mt5_demo_execution_provider import MT5DemoExecutionProvider

        reader = MT5DemoExecutionProvider()._external_mt5_read
    options: dict[str, Any] = {"portable": os.getenv("MT5_PORTABLE", "0") == "1"}
    if terminal_path is not None:
        options["terminal_path"] = terminal_path
    return reader("m29_sequence", **options)
