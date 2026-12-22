"""Poke adapter: fold structured fields into the existing webhook helper."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from . import ProviderResult

if TYPE_CHECKING:
    from send_notification import Notification, ProviderSpec


def default_helper() -> Path:
    return (
        Path(__file__).resolve().parents[3]
        / "poke-notify"
        / "scripts"
        / "send_notification.py"
    )


def fold_message(notification: Notification) -> str:
    head = " — ".join(part for part in (notification.title.strip(), notification.subtitle.strip()) if part)
    body = notification.message.strip()
    if not head:
        return body
    if body.startswith(head):
        return body
    return f"{head}: {body}"


def run(mode: str, notification: Notification, spec: ProviderSpec, **_kwargs) -> ProviderResult:
    if not os.environ.get("POKE_API_KEY", "").strip():
        return ProviderResult("poke", "skipped", "POKE_API_KEY is not set")

    helper = Path(spec.helper) if spec.helper else default_helper()
    if not helper.is_file():
        return ProviderResult("poke", "failed", "helper not found")
    command = [
        sys.executable,
        str(helper),
        f"--{mode}",
        f"--message={fold_message(notification)}",
    ]
    try:
        completed = subprocess.run(
            command,
            check=False,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=max(notification.timeout, 5),
        )
    except FileNotFoundError as exc:
        return ProviderResult("poke", "failed", f"helper unavailable: {exc}")
    except subprocess.TimeoutExpired:
        if mode == "check":
            return ProviderResult("poke", "failed", "helper timed out during check")
        return ProviderResult("poke", "indeterminate", "helper timed out")

    if completed.returncode == 0:
        if mode == "check":
            return ProviderResult("poke", "checked", "helper ok")
        if re.match(r"HTTP 2[0-9]{2}(?:\n|$)", completed.stdout):
            return ProviderResult("poke", "pending", "webhook accepted, delivery unconfirmed")
    if mode == "send":
        return ProviderResult("poke", "indeterminate", "delivery unconfirmed")
    return ProviderResult("poke", "failed", f"helper failed (exit {completed.returncode})")
