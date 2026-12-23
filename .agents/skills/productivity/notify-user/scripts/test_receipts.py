"""Exercise actual entry points against private, disposable transports."""
from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import receipts
import send_notification as cli
from adapters import ValidationError

HELPER = """
import os, sys, time
from pathlib import Path
mode = sys.argv[1]
with open('calls', 'a') as log:
    print(Path(__file__).stem, mode, file=log)
if mode == '--check':
    if os.getenv('BROKEN'):
        print('ERROR: literal shortcut body', file=sys.stderr)
        sys.exit(1)
    print('OK: available')
elif os.getenv('CRASH'):
    Path('dispatched').touch()
    time.sleep(1)
elif os.getenv('TIMEOUT'):
    time.sleep(10)
elif os.getenv('FAIL'):
    print('Shortcut failed with exit 1', file=sys.stderr)
    sys.exit(1)
elif os.getenv('UNKNOWN'):
    print('WARN: timed out')
else:
    print('HTTP 202' if Path(__file__).stem == 'poke' else 'OK: delivered')
"""


class Receipts(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        home = patch.dict(os.environ, {"HOME": str(self.root)})
        home.start()
        self.addCleanup(home.stop)
        self.buddy_hint = self.root / ".codex" / "plugins" / "codex-buddy"
        self.buddy_hint.mkdir(parents=True)
        self.env = dict(HOME=str(self.root), PATH=str(self.root), POKE_API_KEY="fake", PYTHONDONTWRITEBYTECODE="1")
        event = ("task", "ready", "r1")
        self.note = cli.Notification("Codex", "Codex", "private fixture",
                                     notification_id=receipts.event_id(*event), event=event)
        self.config = self.root / "providers.toml"
        self.calls = self.root / "calls"
        self.config.write_text("")
        for provider in ("actionbuddy", "poke", "codexbuddy"):
            helper = self.root / (provider + ".py")
            helper.write_text(HELPER)
            with self.config.open("a") as out:
                print(f'[[providers]]\nid="{provider}"\nhelper="{helper}"', file=out)
        self.action, self.poke, self.buddy = cli.load_providers(self.config)
        receipts.initialize()

    def prepare(self, spec, consent="authorized-fallback"):
        receipts.prepare(self.note, spec, "codex", consent, "verified fixture", int(time.time()) + 60)

    def start(self, *flags, **env):
        return subprocess.Popen(
            [sys.executable, cli.__file__, "--config", str(self.config), "--json",
             "--message=private fixture", "--task=task", "--event-type=ready", "--revision=r1", "--harness=codex", *flags],
            cwd=self.root, env={**self.env, **env}, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )

    def expect(self, process, code, status=None):
        out, err = process.communicate(timeout=15)
        self.assertEqual(process.returncode, code, err + out)
        if status:
            self.assertEqual(json.loads(out)["notification_status"], status)
        self.assertNotIn("private fixture", out + err)

    def send(self, provider="actionbuddy", **env):
        return self.start("--send", "--provider=" + provider, **env)

    def test_usage_is_never_uncertain(self):
        for flags in ([], ["--provider=codexbuddy"], ["--provider=unknown"],
                      ["--provider=poke", "--provider=actionbuddy"]):
            self.expect(self.start("--send", *flags), 2)
        self.assertFalse(self.calls.exists())

    def test_targeted_and_inventory_wiring_failure(self):
        for flags in ([], ["--provider=actionbuddy"]):
            self.expect(self.start("--check", *flags, BROKEN="yes"), 1, "failed")
        self.prepare(self.action)
        self.expect(self.send(BROKEN="yes"), 1, "unavailable")
        self.assertNotIn("--send", self.calls.read_text())

    def test_disabled_and_missing_send_or_check(self):
        self.prepare(self.action)
        for provider in ('id="actionbuddy"\nenabled=false', 'id="poke"'):
            self.config.write_text("[[providers]]\n" + provider)
            for mode in ("--check", "--send"):
                self.expect(self.start(mode, "--provider=actionbuddy"), 1)
        self.assertFalse(self.calls.exists())

    def test_two_producers_only_one_delivery(self):
        self.prepare(self.action)
        producers = [self.send(), self.send()]
        results = [p.communicate(timeout=10) for p in producers]
        self.assertIn(0, [p.returncode for p in producers])
        self.assertTrue(all(p.returncode in (0, 3) for p in producers), results)
        self.expect(self.send(), 0, "sent")
        self.assertEqual(self.calls.read_text().count("actionbuddy --send"), 1)
        self.assertNotIn("poke", self.calls.read_text())
        self.assertNotIn(b"private fixture", receipts.path().read_bytes())

    def test_competing_routes_and_changed_binding(self):
        self.prepare(self.action)
        with self.assertRaises(sqlite3.IntegrityError):
            self.prepare(self.poke, "explicit-poke")
        self.expect(self.send("poke"), 1)
        for flag in ("--title=changed", "--harness=claude", "--caller-namespace-id=other"):
            self.expect(self.start("--send", "--provider=actionbuddy", flag), 1)
        self.assertFalse(self.calls.exists())

    def test_crash_after_side_effect_before_receipt(self):
        self.prepare(self.action)
        producer = self.send(CRASH="1")
        for _ in range(300):
            if (self.root / "dispatched").exists():
                break
            time.sleep(.01)
        producer.kill()
        producer.communicate(timeout=5)
        self.assertTrue((self.root / "dispatched").exists())
        self.expect(self.send(), 3, "indeterminate")
        receipts.record(self.note, self.action, "codex", "sent", "verified provider receipt")
        self.expect(self.send(), 0, "sent")
        self.assertEqual(self.calls.read_text().count("--send"), 1)

    def test_consent_and_missing_store(self):
        self.expect(self.send(), 1)
        for consent, proof, expires in [("chat", "proof", 60), ("explicit-poke", "", 60),
                                        ("explicit-poke", "proof", -1)]:
            with self.assertRaises(ValidationError):
                receipts.prepare(self.note, self.poke, "codex", consent, proof, int(time.time()) + expires)
        self.prepare(self.action)
        with patch("receipts.time.time", return_value=time.time() + 120), self.assertRaises(ValidationError):
            receipts.claim(self.note, self.action, "codex")
        receipts.path().rename(self.root / "offline")
        self.expect(self.send(), 1)
        self.assertFalse(receipts.path().exists())
        self.assertFalse(self.calls.exists())

    def test_buddy_timeout_and_same_id_replay(self):
        self.prepare(self.buddy, "host-opt-in")
        flags = ("--reserve-buddy", "--provider=codexbuddy")
        self.expect(self.start(*flags), 0, "reserved")
        receipts.record(self.note, self.buddy, "codex", "indeterminate", "timeout")
        self.expect(self.start(*flags), 3, "indeterminate")
        self.expect(self.send(), 1)
        receipts.record(self.note, self.buddy, "codex", "sent", "same-ID verified")
        self.expect(self.start(*flags), 1, "sent")
        self.assertFalse(self.calls.exists())

    def test_two_native_producers_only_one_reservation(self):
        self.prepare(self.buddy, "chat")
        processes = [self.start("--reserve-buddy", "--provider=codexbuddy") for _ in range(2)]
        statuses = [json.loads(p.communicate(timeout=10)[0])["notification_status"] for p in processes]
        self.assertCountEqual(statuses, ["reserved", "indeterminate"])
        receipts.record(self.note, self.buddy, "codex", "pending", "accepted")
        self.expect(self.start("--reserve-buddy", "--provider=codexbuddy"), 3, "pending")

    def test_actionbuddy_nonzero(self):
        self.prepare(self.action)
        self.expect(self.send(FAIL="1"), 3, "indeterminate")
        self.expect(self.send(), 3, "indeterminate")
        self.assertEqual(self.calls.read_text().count("--send"), 1)

    def test_poke_accepted_only(self):
        self.prepare(self.poke, "explicit-poke")
        self.expect(self.send("poke"), 3, "pending")
        self.expect(self.send("poke"), 3, "pending")
        self.assertEqual(self.calls.read_text().splitlines(), ["poke --check", "poke --send"])

    def test_poke_missing_key(self):
        self.prepare(self.poke, "explicit-poke")
        self.expect(self.send("poke", POKE_API_KEY=""), 1, "unavailable")
        self.assertFalse(self.calls.exists())

    def test_poke_nonzero(self):
        self.prepare(self.poke, "explicit-poke")
        self.expect(self.send("poke", FAIL="1"), 3, "indeterminate")

    def test_poke_timeout(self):
        self.prepare(self.poke, "explicit-poke")
        self.expect(self.start("--send", "--provider=poke", "--timeout=1", TIMEOUT="1"), 3, "indeterminate")

    def replace(self, version=1):
        receipts.prepare(self.note, self.action, "codex", "authorized-fallback", "fresh source",
                         int(time.time()) + 60, replace_version=version)

    def test_derived_id_and_status_never_claim(self):
        self.prepare(self.action)
        for _ in range(2):
            proc = self.start("--status")
            data = json.loads(proc.communicate(timeout=10)[0])
            self.assertEqual(data, dict(notification_id=self.note.notification_id, state="ready", version=1))
        for alias in ("task-ready-1", "task.ready.r1"):
            self.expect(self.start("--send", "--provider=actionbuddy", "--notification-id=" + alias), 2)
        self.assertFalse(self.calls.exists())

    def test_expired_grant_reauthorized_with_new_version(self):
        with patch("receipts.time.time", return_value=time.time() - 120):
            self.prepare(self.action)
        self.expect(self.send(), 1)
        self.replace()
        with self.assertRaises(ValidationError):
            self.replace()
        self.expect(self.send(), 0, "sent")

    def test_probe_failure_then_recovery(self):
        self.prepare(self.action)
        self.expect(self.send(BROKEN="1"), 1, "unavailable")
        self.assertEqual(receipts.status(self.note.notification_id), ("ready", 1))
        self.expect(self.send(), 0, "sent")
        self.assertEqual(self.calls.read_text().count("--send"), 1)

    def test_unknown_requires_chat_and_native_buddy(self):
        expires = int(time.time()) + 60
        for spec, consent in ((self.buddy, "host-opt-in"), (self.action, "authorized-fallback"),
                              (self.poke, "explicit-poke")):
            with self.subTest(provider=spec.id), self.assertRaises(ValidationError):
                receipts.prepare(self.note, spec, "unknown", consent, "fixture", expires)
        receipts.prepare(self.note, self.buddy, "unknown", "chat", "fixture", expires)
        flags = ("--reserve-buddy", "--provider=codexbuddy", "--harness=unknown")
        self.expect(self.start("--reserve-buddy", "--provider=codexbuddy"), 1)
        self.expect(self.start(*flags), 0, "reserved")
        self.expect(self.start(*flags), 3, "indeterminate")
        # Only a fresh reservation exits zero. A prior send grants no new call.
        for state, code in (("pending", 3), ("sent", 1)):
            receipts.record(self.note, self.buddy, "unknown", state, "fixture")
            self.expect(self.start(*flags), code, state)
        self.assertFalse(self.calls.exists())

    def test_unclaimed_buddy_can_change_route(self):
        self.prepare(self.buddy, "chat")
        self.replace()
        self.expect(self.start("--reserve-buddy", "--provider=codexbuddy"), 1)
        self.expect(self.send(), 0, "sent")

    def test_no_reauthorization_after_possible_delivery(self):
        self.prepare(self.buddy, "chat")
        receipts.claim(self.note, self.buddy, "codex")
        for state in ("in_flight", "indeterminate", "pending", "sent"):
            if state != "in_flight":
                receipts.record(self.note, self.buddy, "codex", state, "native receipt")
            with self.assertRaises(ValidationError):
                self.replace()

    def test_hold_is_terminal(self):
        self.prepare(self.action)
        receipts.record(self.note, self.action, "codex", "held", "source revoked")
        with self.assertRaises(ValidationError):
            self.replace()
        self.expect(self.send(), 1, "held")
        self.assertFalse(self.calls.exists())

    def test_stale_probe_cannot_claim_new_grant(self):
        self.prepare(self.action)
        with patch.dict(cli.RUNNERS, actionbuddy=self.replace_during_probe):
            with self.assertRaises(ValidationError):
                cli.dispatch(self.note, self.action, "codex")
        self.assertEqual(receipts.status(self.note.notification_id), ("ready", 2))

    def replace_during_probe(self, mode, note, spec):
        self.assertEqual(mode, "check")
        self.replace()
        return cli.ProviderResult(spec.id, "checked", "fixture")

    def test_claim_racing_reauthorization(self):
        self.prepare(self.buddy, "chat")
        producer = self.start("--reserve-buddy", "--provider=codexbuddy")
        try:
            self.replace()
        except ValidationError:
            self.expect(producer, 0, "reserved")
            self.expect(self.send(), 1)
        else:
            self.expect(producer, 1)
            self.expect(self.send(), 0, "sent")

    def test_host_refusals_require_fresh_consent_same_binding_and_current_version(self):
        self.prepare(self.buddy, "host-opt-in")
        flags = ("--reserve-buddy", "--provider=codexbuddy")
        for version, code in enumerate(("not_opted_in", "standing_rate_limited"), 1):
            self.expect(self.start(*flags), 0, "reserved")
            with self.assertRaises(ValidationError):
                receipts.host_refusal(self.note, self.buddy, "codex", version - 1, code, "stale")
            receipts.host_refusal(self.note, self.buddy, "codex", version, code, "matching refusal")
            self.expect(self.start(*flags), 1, code)
            with self.assertRaises(ValidationError):
                self.replace(version)
            receipts.prepare(self.note, self.buddy, "codex", "host-opt-in", "fresh opt-in",
                             int(time.time()) + 60, replace_version=version)
            with self.assertRaises(ValidationError):
                self.replace(version + 1)
        self.expect(self.start(*flags), 0, "reserved")

    def test_timeout_cannot_be_reclassified_as_refusal(self):
        self.prepare(self.buddy, "host-opt-in")
        receipts.claim(self.note, self.buddy, "codex")
        with self.assertRaises(ValidationError):
            receipts.host_refusal(self.note, self.buddy, "codex", 1, "timeout", "no result")
        receipts.record(self.note, self.buddy, "codex", "indeterminate", "timeout")
        with self.assertRaises(ValidationError):
            receipts.host_refusal(self.note, self.buddy, "codex", 1, "not_opted_in", "unrelated")

    def test_claude_only_registration_is_a_hint_for_claude_only(self):
        self.buddy_hint.rmdir()
        config = self.root / ".claude.json"
        config.write_text(json.dumps({"history": "codex-buddy", "mcpServers": {
            "codex-buddy": {"command": "fixture", "disabled": True}
        }}))
        flags = ("--provider=codexbuddy", "--harness=claude")
        self.expect(self.start("--check", *flags), 1, "skipped")
        config.write_text(json.dumps({"mcpServers": {"codex-buddy": {"command": "fixture"}}}))
        self.expect(self.start("--check", "--provider=codexbuddy"), 1, "skipped")
        receipts.prepare(self.note, self.buddy, "claude", "chat", "fixture", int(time.time()) + 60)
        self.expect(self.start("--reserve-buddy", *flags), 0, "reserved")
        self.assertFalse(self.calls.exists())

    def test_buddy_without_hints_preserves_ready_for_authorized_fallback(self):
        self.prepare(self.buddy, "chat")
        self.buddy_hint.rmdir()
        self.expect(self.start("--reserve-buddy", "--provider=codexbuddy"), 1, "unavailable")
        self.assertEqual(receipts.status(self.note.notification_id), ("ready", 1))
        self.assertFalse(self.calls.exists())
        self.replace()
        self.expect(self.send(), 0, "sent")

    def test_buddy_hint_loss_after_reservation_does_not_reopen_claim(self):
        self.prepare(self.buddy, "chat")
        self.expect(self.start("--reserve-buddy", "--provider=codexbuddy"), 0, "reserved")
        self.buddy_hint.rmdir()
        self.expect(self.start("--reserve-buddy", "--provider=codexbuddy"), 3, "indeterminate")
        with self.assertRaises(ValidationError):
            self.replace()

    def test_missing_config_is_not_a_receipt_failure(self):
        self.config.unlink()
        for mode in ("--check", "--send"):
            proc = self.start(mode, "--provider=actionbuddy")
            _, err = proc.communicate(timeout=10)
            self.assertEqual(proc.returncode, 1)
            self.assertIn("configuration", err)
            self.assertIn("FileNotFoundError", err)
            self.assertNotIn("reconcile", err)
            self.assertNotIn(str(self.root), err)
        self.assertFalse(self.calls.exists())

    def test_missing_store_is_not_a_config_failure(self):
        receipts.path().rename(self.root / "offline")
        proc = self.start("--status")
        _, err = proc.communicate(timeout=10)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("receipt store", err)
        self.assertNotIn("configuration", err)

    def test_listed_shortcut_reports_unverified_wiring(self):
        Path(self.action.helper).write_text(
            "print('OK: Send Notification is listed; sqlite wiring check skipped (private)')"
        )
        proc = self.start("--check", "--provider=actionbuddy")
        out, _ = proc.communicate(timeout=10)
        self.assertEqual(proc.returncode, 0)
        detail = json.loads(out)["providers"][0]["detail"]
        self.assertIn("wiring unverified", detail)
        self.assertNotIn("private", detail)
        Path(self.action.helper).write_text(
            "import sys\nprint('OK: sqlite wiring check skipped' if '--check' in sys.argv else 'OK: sent')"
        )
        self.prepare(self.action)
        out, _ = self.send().communicate(timeout=10)
        result = json.loads(out)["providers"][0]
        self.assertEqual(result["status"], "sent")
        self.assertIn("wiring unverified", result["detail"])


class Provisioning(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = patch.dict(os.environ, {"HOME": tmp.name})
        home.start()
        self.addCleanup(home.stop)
        self.db = receipts.path()

    def test_permissive_directory_leaves_no_file_and_retry_works(self):
        self.db.parent.mkdir(parents=True)
        self.db.parent.chmod(0o755)
        with self.assertRaises(ValidationError):
            receipts.initialize()
        self.assertFalse(self.db.exists())
        self.db.parent.chmod(0o700)
        receipts.initialize()
        self.assertEqual(self.db.stat().st_mode & 0o777, 0o600)

    def test_schema_failure_leaves_no_ledger_and_never_replaces_a_winner(self):
        with patch.object(receipts, "SCHEMA", "INVALID SQL"), self.assertRaises(sqlite3.Error):
            receipts.initialize()
        self.assertFalse(self.db.exists())
        receipts.initialize()
        original = self.db.stat().st_ino
        with self.assertRaises(FileExistsError):
            receipts.initialize()
        self.assertEqual(self.db.stat().st_ino, original)
