import unittest
from datetime import datetime, timezone
from rar_os.services.ai_resources import recommend
from rar_os.services.ai_resource_ui import render_section


class ResourceUITests(unittest.TestCase):
    def test_unconfigured(self):
        self.assertIn('NOT_CONFIGURED', render_section())

    def test_hold_and_unknown(self):
        stamp = '2026-12-06T06:00:00Z'
        obs = {'antigravity-gemini': {'short': {'remaining': 3, 'observed_utc': stamp},
                                      'weekly': {'remaining': 76, 'observed_utc': stamp}}}
        r = recommend(['architecture'], 'standard', obs, now=datetime(2026,12,6,6,0,tzinfo=timezone.utc))
        doc = render_section(r)
        self.assertIn('HOLD', doc)
        self.assertIn('value="3"', doc)
        self.assertIn('UNKNOWN', doc)
        self.assertEqual(doc.count('<progress '), 2)

    def test_escapes_report_labels(self):
        r = recommend(['content'], 'standard', {})
        r['next'] = '<script>alert(1)</script>'
        doc = render_section(r)
        self.assertNotIn('<script>', doc)
        self.assertIn('&lt;script&gt;', doc)

    def test_policy_and_manual_usage_summary(self):
        r = recommend(['architecture'], 'standard', {})
        usage = {"status": "MANUAL_OBSERVATIONS", "records": 1,
                 "outcomes": {"COMPLETED_REPORTED": 1},
                 "input_tokens": {"known_total": 25, "known_records": 1, "unknown_records": 0},
                 "output_tokens": {"known_total": None, "known_records": 0, "unknown_records": 1}}
        doc = render_section(r, usage)
        self.assertIn('4000 UTF-8 bytes', doc)
        self.assertIn('Read-only review slots: 0', doc)
        self.assertIn('COMPLETED_REPORTED: 1', doc)
        self.assertIn('Output tokens observed: Unknown', doc)
        self.assertIn('not provider telemetry or verified task completion', doc)
        self.assertIn('Local manual usage history', render_section(None, usage))
