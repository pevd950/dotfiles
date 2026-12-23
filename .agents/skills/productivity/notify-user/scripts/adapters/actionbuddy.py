"""ActionBuddy adapter: wrap the existing macOS Shortcuts helper."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from . import ProviderResult

if TYPE_CHECKING:
    from send_notification import Notification, ProviderSpec

LISTED_ONLY = "Shortcut listed, wiring unverified"
UNAVAILABLE_MARKERS = (
    "Shortcuts database not found",
    "shortcuts executable not found",
)
SQLITE_SOFT_MARKERS = (
    "unable to open database file",
    "Operation not permitted",
    "authorization denied",
    "Shortcuts database unreadable",
    "sqlite wiring check skipped",
)
INDETERMINATE_MARKERS = ("WARN:", "timed out")
# Two `shortcuts list` probes (10s each) plus helper cleanup around `shortcuts run`.
HELPER_OVERHEAD_SECONDS = 30


def default_helper() -> Path:
    return (
        Path(__file__).resolve().parents[3]
        / "actionbuddy-notify"
        / "scripts"
        / "send_notification.py"
    )


def classify(returncode: int, stdout: str, stderr: str) -> str:
    text = f"{stdout}\n{stderr}"
    if returncode == 0 and stdout.startswith("OK:"):
        return "ok"
    # A Shortcut may deliver before a later action exits unsuccessfully.
    if "Shortcut failed with exit" in text:
        return "indeterminate"
    if returncode != 0 and "is not listed by shortcuts" in text:
        return "failed"
    if "timed out" in text:
        return "indeterminate"
    if any(marker in text for marker in UNAVAILABLE_MARKERS):
        return "skipped"
    if any(marker in text for marker in SQLITE_SOFT_MARKERS):
        return "indeterminate"
    if any(marker in text for marker in INDETERMINATE_MARKERS):
        return "indeterminate"
    return "failed" if returncode else "indeterminate"


def _cli_option(name: str, value: object) -> str:
    return f"--{name}={value}"


def run(mode: str, notification: Notification, spec: ProviderSpec, **_kwargs) -> ProviderResult:
    helper = Path(spec.helper) if spec.helper else default_helper()
    if not helper.is_file():
        return ProviderResult("actionbuddy", "failed", f"helper not found: {helper}")
    timeout = max(notification.timeout, 1)
    command = [
        sys.executable,
        str(helper),
        f"--{mode}",
        _cli_option("title", notification.title),
        _cli_option("subtitle", notification.subtitle),
        _cli_option("message", notification.message),
        _cli_option("timeout", timeout),
    ]
    try:
        completed = subprocess.run(
            command,
            check=False,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout + HELPER_OVERHEAD_SECONDS,
        )
    except FileNotFoundError as exc:
        return ProviderResult("actionbuddy", "skipped", f"helper unavailable: {exc}")
    except subprocess.TimeoutExpired:
        if mode == "check":
            return ProviderResult("actionbuddy", "failed", "helper timed out during check")
        return ProviderResult("actionbuddy", "indeterminate", "helper timed out")

    status = classify(completed.returncode, completed.stdout, completed.stderr)
    if mode == "send" and status != "ok":
        # Once the helper starts, diagnostics can include post-delivery
        # wiring checks. Only a missing executable proves no invocation.
        if completed.stderr.startswith("ERROR: shortcuts executable not found;"):
            return ProviderResult("actionbuddy", "skipped", "ActionBuddy unavailable")
        return ProviderResult("actionbuddy", "indeterminate", "delivery unconfirmed")
    if status == "ok":
        if "sqlite wiring check skipped" in completed.stdout:
            if mode == "check":
                return ProviderResult("actionbuddy", "checked", LISTED_ONLY)
            return ProviderResult("actionbuddy", "sent", "Shortcut ran, wiring unverified")
        reported = "checked" if mode == "check" else "sent"
        return ProviderResult("actionbuddy", reported, "helper ok")
    if status == "skipped":
        return ProviderResult("actionbuddy", status, "ActionBuddy unavailable")
    if status == "indeterminate":
        return ProviderResult("actionbuddy", status, "ActionBuddy indeterminate")
    return ProviderResult("actionbuddy", "failed", f"helper failed (exit {completed.returncode})")
