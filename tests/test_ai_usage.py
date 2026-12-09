import hashlib
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from rar_os.core.paths import Stop
from rar_os.services import ai_usage

NOW = datetime(2026, 12, 6, 6, tzinfo=timezone.utc)
OBSERVED = {"branch": "ai/demo", "head": "a" * 40, "dirty": False}
TASK = {"id": "T1", "branch": "ai/demo", "state": "REVIEW"}
EVENT = {"task_id": "T1", "head": "a" * 40, "model": "gemini-carbon", "pool": "gemini", "observed_utc": "2026-12-06T06:00:00Z", "input_tokens": 1200, "output_tokens": None, "outcome": "COMPLETED_REPORTED"}


def writer(path, raw, expected=None, create=False):
    if create:
        with path.open("xb") as f:
            f.write(raw)
    else:
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise Stop("Changed")
        path.write_bytes(raw)


class UsageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def preview(self, event=EVENT, **kw):
        return ai_usage.prepare(self.folder, event, OBSERVED, TASK, now=NOW, **kw)[0]

    def record(self, event=EVENT, **kw):
        p = self.preview(event, **kw)
        return ai_usage.apply(self.folder, event, OBSERVED, TASK, p["plan_digest"], writer, now=NOW, **kw)

    def test_preview_and_record(self):
        p = self.preview(validation_sha256="f" * 64)
        self.assertFalse((self.folder / ai_usage.NAME).exists())
        self.assertFalse(p["outcome_verified"])
        with self.assertRaises(Stop):
            ai_usage.apply(self.folder, EVENT, OBSERVED, TASK, "wrong", writer, now=NOW)
        recorded = self.record(validation_sha256="f" * 64)
        self.assertEqual(recorded["status"], "RECORDED")
        rows, _ = ai_usage.read(self.folder)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["receipt_id"], recorded["receipt"]["receipt_id"])
        s = ai_usage.summary(rows)
        self.assertEqual(s["input_tokens"]["known_total"], 1200)
        self.assertIsNone(s["output_tokens"]["known_total"])
        self.assertEqual(s["output_tokens"]["unknown_records"], 1)
        self.assertFalse(s["outcome_verified"])

    def test_duplicate_and_stale_preview(self):
        next_event = dict(EVENT, observed_utc="2026-12-06T05:59:00Z")
        p = self.preview(next_event)
        self.record()
        with self.assertRaises(Stop):
            self.preview(dict(EVENT, outcome="FAILED_REPORTED"))
        with self.assertRaises(Stop):
            ai_usage.apply(self.folder, next_event, OBSERVED, TASK, p["plan_digest"], writer, now=NOW)
        self.record(next_event)
        self.assertEqual(len(ai_usage.read(self.folder)[0]), 2)

    def test_event_validation(self):
        for event in (dict(EVENT, input_tokens=True), dict(EVENT, output_tokens=-1), dict(EVENT, observed_utc="2026-12-06T06:01:00Z"), dict(EVENT, secret="no"), dict(EVENT, outcome="PASS")):
            with self.assertRaises(Stop):
                self.preview(event)
        with self.assertRaises(Stop):
            ai_usage.parse_event(b'{"task_id":"T1","task_id":"T2"}')

    def test_task_head_and_dirty_binding(self):
        for observed, task in ((dict(OBSERVED, dirty=True), TASK), (dict(OBSERVED, head="b" * 40), TASK), (OBSERVED, dict(TASK, id="T2")), (OBSERVED, dict(TASK, branch="ai/other"))):
            with self.assertRaises(Stop):
                ai_usage.prepare(self.folder, EVENT, observed, task, now=NOW)

    def test_tampering_and_size_bound(self):
        self.record()
        path = self.folder / ai_usage.NAME
        data = json.loads(path.read_text())
        data["rows"][0]["event"]["input_tokens"] = 999
        path.write_text(json.dumps(data))
        with self.assertRaises(Stop):
            ai_usage.read(self.folder)
        path.write_bytes(b" " * (ai_usage.MAX_BYTES + 1))
        with self.assertRaises(Stop):
            ai_usage.read(self.folder)
