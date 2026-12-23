"""One local dispatcher for all producers. Only the trusted owner prepares events.

This is a concurrency boundary between cooperating callers, not an access
control boundary against code running under the same OS account.
"""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import stat
import tempfile
import time
from contextlib import closing, contextmanager
from pathlib import Path

from adapters import ValidationError, codexbuddy

CONSENT = {
    "codexbuddy": {"chat", "host-opt-in"},
    "actionbuddy": {"authorized-fallback"},
    "poke": {"explicit-poke"},
}
HARNESSES = ("codex", "claude", "cursor", "grok", "copilot", "cli", "unknown")
SCHEMA = """CREATE TABLE events (
 event TEXT PRIMARY KEY NOT NULL, binding TEXT NOT NULL, provider TEXT NOT NULL,
 harness TEXT NOT NULL, consent TEXT NOT NULL, proof TEXT NOT NULL, expires INTEGER NOT NULL,
 version INTEGER NOT NULL, state TEXT NOT NULL, evidence TEXT, updated INTEGER NOT NULL
)"""


def path():
    return Path.home() / ".local/state/notify-user/events.sqlite3"


def initialize():
    """One-time provisioning on the designated writer. Never called by a producer."""
    db = path()
    db.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    _require_private(db.parent, stat.S_ISDIR)
    # Publish only a committed schema. A concurrent initializer can win the
    # link race without exposing an empty ledger or losing its own database.
    with tempfile.TemporaryDirectory(dir=db.parent) as staging:
        candidate = Path(staging) / db.name
        candidate.touch(mode=0o600, exist_ok=False)
        with _transaction(candidate) as conn:
            conn.execute(SCHEMA)
        os.link(candidate, db)


def _require_private(item, kind):
    info = item.lstat()
    if not kind(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValidationError("receipt store must be private on the designated writer")


@contextmanager
def _transaction(db, read_only=False):
    _require_private(db.parent, stat.S_ISDIR)
    _require_private(db, stat.S_ISREG)
    mode = "ro" if read_only else "rw"
    with closing(sqlite3.connect(db.as_uri() + "?mode=" + mode, uri=True)) as conn:
        if read_only:
            yield conn
            return
        conn.execute("PRAGMA synchronous=FULL")
        conn.execute("PRAGMA fullfsync=ON")
        conn.execute("BEGIN IMMEDIATE")
        yield conn
        conn.commit()


def digest(fields):
    return hashlib.sha256(json.dumps(fields, separators=(",", ":")).encode()).hexdigest()


def event_id(task, kind, revision):
    """Use exact source identifiers, preserving case and component boundaries."""
    if any(not isinstance(x, str) or not x or x.strip() != x for x in (task, kind, revision)):
        raise ValidationError("canonical task, event type and revision required")
    return "event." + digest([task, kind, revision])


def status(event):
    """Read without invoking any adapter, even for a ready event."""
    with _transaction(path(), read_only=True) as conn:
        row = conn.execute("SELECT state, version FROM events WHERE event=?", (event,)).fetchone()
        if not row:
            raise ValidationError("unknown event")
        return row


def binding(note, spec, harness):
    if not note.event or note.notification_id != event_id(*note.event):
        raise ValidationError("use the derived canonical notification ID")
    if harness not in HARNESSES or spec.id not in CONSENT or not spec.enabled:
        raise ValidationError("unsupported dispatcher, harness or route")
    if not all(codexbuddy.ID_PATTERN.fullmatch(key)
               for key in (note.notification_id, note.caller_namespace_id)):
        raise ValidationError("use stable event and namespace IDs")
    if spec.id == "codexbuddy":
        codexbuddy.validate_fields(note)
    elif note.destination:
        raise ValidationError("only native Buddy supports a destination")
    if spec.helper and not Path(spec.helper).is_absolute():
        raise ValidationError("use an absolute provider helper path")
    return digest([note.notification_id, note.caller_namespace_id, harness, spec.id,
                   spec.helper, note.title, note.subtitle, note.message, note.destination])


def prepare(note, spec, harness, consent, proof, expires, *, replace_version=None):
    """Owner only. Reauthorize only with proof of no dispatch or definitive Host refusal."""
    key = binding(note, spec, harness)
    if harness == "unknown" and (spec.id != "codexbuddy" or consent != "chat"):
        raise ValidationError("unknown MCP caller requires exact chat consent and native Buddy")
    if (consent not in CONSENT[spec.id] or (consent == "host-opt-in" and harness == "cli")
            or not proof.strip() or type(expires) is not int or expires <= time.time()):
        raise ValidationError("missing, mismatched or expired authorization")
    with _transaction(path()) as conn:
        fields = (key, spec.id, harness, consent, digest(proof), expires, int(time.time()))
        if replace_version is None:
            conn.execute("""INSERT INTO events
                         (binding,provider,harness,consent,proof,expires,updated,event,version,state)
                         VALUES (?,?,?,?,?,?,?,?,1,'ready')""", (*fields, note.notification_id))
        else:
            changed = conn.execute(
                """UPDATE events SET binding=?, provider=?, harness=?, consent=?, proof=?,
                   expires=?, updated=?, version=version+1, state='ready'
                   WHERE event=? AND version=? AND
                   ((state='ready' AND evidence IS NULL) OR
                    (state IN ('ready','not_opted_in','standing_rate_limited') AND binding=?))""",
                (*fields, note.notification_id, replace_version, key))
            if changed.rowcount != 1:
                raise ValidationError("stale version or event already claimed")


def claim(note, spec, harness, *, probe=False, version=None):
    """Return consent only to the winner, after the reservation is durable."""
    key = binding(note, spec, harness)
    with _transaction(path(), read_only=probe) as conn:
        row = conn.execute("SELECT binding, state, consent, expires, version FROM events WHERE event=?",
                           (note.notification_id,)).fetchone()
        if not row or row[0] != key:
            raise ValidationError("missing owner reservation or event mismatch")
        _, state, consent, expires, current = row
        if state != "ready":
            return state, None
        if expires <= time.time():
            raise ValidationError("expired authorization")
        if probe:
            return state, current
        if version is not None and version != current:
            raise ValidationError("authorization changed during probe")
        conn.execute("UPDATE events SET state='in_flight', updated=? WHERE event=?",
                     (int(time.time()), note.notification_id))
        return "in_flight", consent


def host_refusal(note, spec, harness, version, code, evidence):
    """Owner only. Accept only the matching Host response to this standing attempt."""
    if code not in ("not_opted_in", "standing_rate_limited") or not evidence.strip():
        raise ValidationError("only definitive Host refusals qualify")
    key = binding(note, spec, harness)
    with _transaction(path()) as conn:
        changed = conn.execute(
            """UPDATE events SET state=?, evidence=?, updated=?
               WHERE event=? AND version=? AND binding=? AND provider='codexbuddy'
               AND consent='host-opt-in' AND state='in_flight'""",
            (code, digest(evidence), int(time.time()), note.notification_id, version, key))
        if changed.rowcount != 1:
            raise ValidationError("stale or mismatched Host response")


def record(note, spec, harness, outcome, evidence):
    """Owner reconciliation requires a verified receipt. Nothing reopens a claim."""
    if outcome not in {"pending", "sent", "held", "indeterminate"} or not evidence.strip():
        raise ValidationError("missing receipt or unsupported outcome")
    key = binding(note, spec, harness)
    with _transaction(path()) as conn:
        result = conn.execute(
            """UPDATE events SET state=?, evidence=?, updated=?
               WHERE event=? AND binding=? AND
               (state='in_flight' OR (state='ready' AND ?='held') OR
                (state='indeterminate' AND ?='pending') OR
                (state IN ('indeterminate','pending') AND ? IN ('sent','held')))""",
            (outcome, digest(evidence), int(time.time()), note.notification_id, key, outcome, outcome, outcome))
        if result.rowcount != 1:
            raise ValidationError("receipt conflict, reconcile with the original owner")
