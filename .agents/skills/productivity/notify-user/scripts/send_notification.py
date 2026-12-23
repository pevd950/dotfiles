#!/usr/bin/env python3
"""Probe configured adapters or send one explicitly targeted notification.

Native Codex Buddy delivery belongs to the Host. See SKILL.md for consent,
event receipts and fallback eligibility.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import stat
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import receipts
from adapters import ProviderResult, ValidationError
from adapters import actionbuddy, codexbuddy, poke

SKILL_DIR = Path(__file__).resolve().parents[1]
DEFAULT_TITLE = "Codex"
DEFAULT_SUBTITLE = "Codex"
DEFAULT_NAMESPACE = "notify-user"
_TOML_WS = " \t"
_PROVIDERS_HEADER = re.compile(r"^\[\[[ \t]*providers[ \t]*\]\]$")


def _toml_ws_strip(value: str) -> str:
    return value.strip(_TOML_WS)
RUNNERS: dict[str, Callable[..., ProviderResult]] = {
    "actionbuddy": actionbuddy.run,
    "poke": poke.run,
    "codexbuddy": codexbuddy.run,
}


@dataclass(frozen=True)
class Notification:
    title: str
    subtitle: str
    message: str
    destination: str = ""
    caller_namespace_id: str = DEFAULT_NAMESPACE
    notification_id: str = ""
    timeout: int = 30
    event: tuple[str, str, str] | None = None


@dataclass(frozen=True)
class ProviderSpec:
    id: str
    enabled: bool
    helper: str | None = None


def bundled_config_path() -> Path:
    return SKILL_DIR / "config" / "providers.example.toml"


def user_config_path() -> Path:
    xdg = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(xdg) / "notify-user" / "providers.toml"


def resolve_config_path(explicit: str | None) -> Path:
    if explicit:
        return Path(explicit)
    env = os.environ.get("NOTIFY_USER_CONFIG")
    if env:
        return Path(env)
    user = user_config_path()
    try:
        info = os.lstat(user)
    except FileNotFoundError:
        return bundled_config_path()
    except OSError as exc:
        raise ValidationError("unable to inspect user config path") from exc
    if stat.S_ISLNK(info.st_mode):
        try:
            info = os.stat(user)
        except OSError as exc:
            raise ValidationError("unable to inspect user config path") from exc
    if stat.S_ISREG(info.st_mode):
        return user
    return bundled_config_path()


def _parse_toml_scalar(raw: str):
    value = _toml_ws_strip(raw)
    if value in {"true", "false"}:
        return value == "true"
    if value.startswith('"') and value.endswith('"') and len(value) >= 2:
        if not _quoted_scalar_is_well_formed(value, '"', allow_escape=True):
            raise ValidationError(f"invalid TOML scalar: {raw!r}")
        return _unescape_toml_basic(value[1:-1])
    if value.startswith("'") and value.endswith("'") and len(value) >= 2:
        if "'" in value[1:-1]:
            raise ValidationError(f"invalid TOML scalar: {raw!r}")
        return value[1:-1]
    raise ValidationError(f"invalid TOML scalar: {raw!r}")


def _quoted_scalar_is_well_formed(value: str, quote: str, *, allow_escape: bool) -> bool:
    inner = value[1:-1]
    if not allow_escape:
        return quote not in inner
    escaped = False
    for char in inner:
        if escaped:
            escaped = False
            continue
        if char == "\\":
            escaped = True
            continue
        if char == quote:
            return False
    return True


def _strip_toml_comment(line: str) -> str:
    in_single = False
    in_double = False
    escaped = False
    for index, char in enumerate(line):
        if in_double:
            if escaped:
                escaped = False
                continue
            if char == "\\":
                escaped = True
                continue
            if char == '"':
                in_double = False
            continue
        if char == "'" and not in_double:
            in_single = not in_single
        elif char == '"' and not in_single:
            in_double = True
        elif char == "#" and not in_single and not in_double:
            return line[:index]
    return line


def _unescape_toml_basic(value: str) -> str:
    out: list[str] = []
    replacements = {"b": "\b", "t": "\t", "n": "\n", "f": "\f", "r": "\r", '"': '"', "\\": "\\"}
    index = 0
    while index < len(value):
        char = value[index]
        if char != "\\":
            out.append(char)
            index += 1
            continue
        index += 1
        if index >= len(value):
            raise ValidationError("invalid TOML escape: trailing backslash")
        code = value[index]
        if code in replacements:
            out.append(replacements[code])
            index += 1
            continue
        if code in {"u", "U"}:
            width = 4 if code == "u" else 8
            hexdigits = value[index + 1 : index + 1 + width]
            if len(hexdigits) != width or any(
                digit not in "0123456789abcdefABCDEF" for digit in hexdigits
            ):
                raise ValidationError(f"invalid TOML unicode escape: \\{code}{hexdigits}")
            ordinal = int(hexdigits, 16)
            if ordinal > 0x10FFFF or 0xD800 <= ordinal <= 0xDFFF:
                raise ValidationError(f"invalid TOML unicode escape: \\{code}{hexdigits}")
            out.append(chr(ordinal))
            index += 1 + width
            continue
        raise ValidationError(f"invalid TOML escape: \\{code}")
    return "".join(out)


def load_providers(path: Path) -> list[ProviderSpec]:
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise ValidationError(f"{path}: not valid UTF-8") from exc
    providers: list[ProviderSpec] = []
    current: dict[str, object] | None = None
    for raw in text.splitlines():
        line = _toml_ws_strip(_strip_toml_comment(raw))
        if not line:
            continue
        if _PROVIDERS_HEADER.fullmatch(line):
            if current is not None:
                providers.append(_provider_from_mapping(current))
            current = {}
            continue
        if current is None:
            raise ValidationError(f"{path}: keys must appear under [[providers]]")
        if "=" not in line:
            raise ValidationError(f"{path}: invalid line {raw!r}")
        key, value = line.split("=", 1)
        key = _toml_ws_strip(key)
        if key in current:
            raise ValidationError(f"{path}: duplicate key {key!r}")
        current[key] = _parse_toml_scalar(value)
    if current is not None:
        providers.append(_provider_from_mapping(current))
    if not providers:
        raise ValidationError(f"{path}: no [[providers]] entries")
    seen: set[str] = set()
    for provider in providers:
        if provider.id in seen:
            raise ValidationError(f"{path}: duplicate provider id {provider.id!r}")
        seen.add(provider.id)
    return providers


def _provider_from_mapping(mapping: dict[str, object]) -> ProviderSpec:
    provider_id = mapping.get("id")
    if not isinstance(provider_id, str) or not provider_id.strip():
        raise ValidationError("provider id is required")
    if provider_id != provider_id.strip():
        raise ValidationError("provider id must not have surrounding whitespace")
    unknown = sorted(set(mapping) - {"id", "enabled", "helper"})
    if unknown:
        raise ValidationError(f"{provider_id}: unknown keys: {', '.join(unknown)}")
    enabled = mapping.get("enabled", True)
    if not isinstance(enabled, bool):
        raise ValidationError(f"{provider_id}: enabled must be a boolean")
    helper = mapping.get("helper")
    if helper is not None and not isinstance(helper, str):
        raise ValidationError(f"{provider_id}: helper must be a string")
    return ProviderSpec(id=provider_id, enabled=enabled, helper=helper)


def validate_notification(notification: Notification) -> None:
    if not notification.message or not notification.message.strip():
        raise ValidationError("message must be a non-empty string")
    if not notification.title.strip():
        raise ValidationError("title must be a non-empty string")


def check_providers(
    notification: Notification,
    providers: list[ProviderSpec],
    runners: dict[str, Callable[..., ProviderResult]] | None = None,
    *, harness: str | None = None,
) -> tuple[list[ProviderResult], str]:
    validate_notification(notification)
    dispatch = RUNNERS if runners is None else runners
    results: list[ProviderResult] = []
    for spec in providers:
        if not spec.enabled:
            results.append(
                ProviderResult(spec.id, "disabled", "disabled in config (not a silent fallback)")
            )
            continue
        runner = dispatch.get(spec.id)
        if runner is None:
            results.append(ProviderResult(spec.id, "failed", "unknown provider id"))
            continue
        try:
            options = {"harness": harness} if spec.id == "codexbuddy" and harness else {}
            results.append(runner("check", notification, spec, **options))
        except Exception:
            status = "failed"
            results.append(ProviderResult(spec.id, status, "provider raised an unexpected error"))
    bad = any(item.status in {"failed", "indeterminate"} for item in results)
    return results, "failed" if bad else "checked"


def dispatch(note: Notification, spec: ProviderSpec, harness: str) -> ProviderResult:
    validate_notification(note)
    native = spec.id == "codexbuddy"
    state, value = receipts.claim(note, spec, harness, probe=True)
    if state == "ready":
        # A failed health check is safe to repeat. Claim after the check so
        # expiry, revocation and competing writers are observed before send.
        results, _ = check_providers(note, [spec], harness=harness)
        if results[0].status != "checked":
            return ProviderResult(spec.id, "unavailable", results[0].detail)
        state, value = receipts.claim(note, spec, harness, version=value)
    if value is None:
        status = "indeterminate" if state == "in_flight" else state
        return ProviderResult(spec.id, status, "existing receipt, no new attempt")
    if native:
        return ProviderResult(spec.id, "reserved", value)

    # The claim survives any crash, including between provider success and commit.
    try:
        result = RUNNERS[spec.id]("send", note, spec)
        if spec.id == "actionbuddy" and result.status == "sent" and results[0].detail == actionbuddy.LISTED_ONLY:
            result = ProviderResult(spec.id, "sent", "Shortcut ran, wiring unverified")
        outcome = result.status if result.status in ("sent", "indeterminate", "pending") else "held"
        receipts.record(note, spec, harness, outcome, result.detail)
    except Exception:
        return ProviderResult(spec.id, "indeterminate", "reconcile with the dispatcher")
    return ProviderResult(spec.id, outcome, result.detail)


def redact_detail(detail: str) -> str:
    text = detail
    home = str(Path.home())
    if home:
        text = text.replace(home, "$HOME")
    api_key = os.environ.get("POKE_API_KEY", "")
    if api_key:
        text = text.replace(api_key, "$POKE_API_KEY")
    return text


def format_report(results: list[ProviderResult], status: str) -> str:
    lines = [f"{item.provider}: {item.status} — {redact_detail(item.detail)}" for item in results]
    lines.append(f"notification_status: {status}")
    return "\n".join(lines)


_VALUED_FLAGS = (
    "--title",
    "--subtitle",
    "--message",
    "--destination",
    "--caller-namespace-id",
    "--notification-id",
    "--timeout",
    "--config",
    "--provider",
    "--harness", "--task", "--event-type", "--revision",
)
_SWITCH_FLAGS = frozenset(_VALUED_FLAGS + ("--check", "--send", "--reserve-buddy", "--status", "--json", "--help", "-h"))


def _is_recognized_switch(token: str) -> bool:
    if token in _SWITCH_FLAGS:
        return True
    return any(token.startswith(f"{flag}=") for flag in _VALUED_FLAGS)


def _attach_valued_flags(argv: list[str]) -> list[str]:
    attached: list[str] = []
    index = 0
    while index < len(argv):
        token = argv[index]
        if token in _VALUED_FLAGS and index + 1 < len(argv):
            nxt = argv[index + 1]
            if not _is_recognized_switch(nxt):
                attached.append(f"{token}={nxt}")
                index += 2
                continue
        attached.append(token)
        index += 1
    return attached


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="Validate and probe enabled providers without sending")
    mode.add_argument("--send", action="store_true", help="Send via one enabled --provider (actionbuddy or poke)")
    mode.add_argument("--reserve-buddy", action="store_true", help="Claim once before native Buddy invocation")
    mode.add_argument("--status", action="store_true", help="Inspect the receipt without dispatch")
    parser.add_argument("--task", help="Canonical source task ID")
    parser.add_argument("--event-type", help="Canonical event type")
    parser.add_argument("--revision", help="Canonical source revision")
    parser.add_argument("--harness", choices=receipts.HARNESSES, help="Actual calling harness")
    parser.add_argument("--title", default=DEFAULT_TITLE, help="Notification title")
    parser.add_argument("--subtitle", default=DEFAULT_SUBTITLE, help="Notification subtitle / reason")
    parser.add_argument("--message", default="", help="Notification body")
    parser.add_argument("--destination", default="", help="Optional HTTPS or codexbuddy destination for Buddy")
    parser.add_argument("--caller-namespace-id", default=DEFAULT_NAMESPACE, help="Buddy callerNamespaceID")
    parser.add_argument("--notification-id", default="", help="Canonical task, event and revision ID shared by producers")
    parser.add_argument("--timeout", type=int, default=30, help="Per-provider helper timeout in seconds")
    parser.add_argument("--config", default=None, help="Provider config TOML (default: example or user override)")
    parser.add_argument("--provider", choices=sorted(RUNNERS), help="Use only this enabled CLI adapter")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON instead of text")
    raw = argv if argv is not None else sys.argv[1:]
    tokens = _attach_valued_flags(raw)
    if sum(t == "--provider" or t.startswith("--provider=") for t in tokens) > 1:
        parser.error("select exactly one provider")
    args = parser.parse_args(tokens)
    if args.send and args.provider not in ("actionbuddy", "poke"):
        parser.error("--send requires --provider=actionbuddy or --provider=poke")
    if args.reserve_buddy and args.provider != "codexbuddy":
        parser.error("--reserve-buddy requires --provider=codexbuddy")
    if not args.status and not args.message:
        parser.error("--message is required")
    if not args.check:
        args.event = (args.task, args.event_type, args.revision)
        try:
            key = receipts.event_id(*args.event)
        except ValidationError as exc:
            parser.error(str(exc))
        if args.notification_id and args.notification_id != key:
            parser.error("mismatched notification ID")
        args.notification_id = key
        if not args.status and not args.harness:
            parser.error("dispatch requires --harness")
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    mode = "check" if args.check else "send"
    notification = Notification(
        title=args.title,
        subtitle=args.subtitle,
        message=args.message,
        destination=args.destination,
        caller_namespace_id=args.caller_namespace_id,
        notification_id=args.notification_id,
        timeout=args.timeout,
        event=getattr(args, "event", None),
    )
    try:
        if args.status:
            state, version = receipts.status(args.notification_id)
            print(json.dumps(dict(notification_id=args.notification_id, state=state, version=version)))
            return 0
        try:
            providers = load_providers(resolve_config_path(args.config))
        except OSError as exc:
            reason = os.strerror(exc.errno) if exc.errno else "read failed"
            print(f"ERROR: provider configuration ({type(exc).__name__}): {reason}", file=sys.stderr)
            return 1
        if args.provider is not None:
            providers = [spec for spec in providers if spec.id == args.provider and spec.enabled]
            if len(providers) != 1:
                raise ValidationError("Requested provider must be configured and enabled exactly once")
        if args.check:
            results, status = check_providers(notification, providers, harness=args.harness)
            if args.provider:
                status = results[0].status
        else:
            result = dispatch(notification, providers[0], args.harness)
            results, status = [result], result.status
    except (OSError, sqlite3.Error) as exc:
        print(f"ERROR: cannot access receipt store ({type(exc).__name__}), reconcile first", file=sys.stderr)
        return 1
    except ValidationError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(
            json.dumps(
                {
                    "notification_status": status,
                    "notification_id": args.notification_id,
                    "providers": [
                        {"provider": item.provider, "status": item.status, "detail": redact_detail(item.detail)}
                        for item in results
                    ],
                },
                indent=2,
            )
        )
    else:
        print(format_report(results, status))

    if mode == "check":
        return 0 if status == "checked" else 1
    if status in ("indeterminate", "pending"):
        return 3  # Delivery is possible. Reconcile before any retry.
    if args.reserve_buddy:
        return 0 if status == "reserved" else 1
    return 0 if status == "sent" else 1


if __name__ == "__main__":
    raise SystemExit(main())
