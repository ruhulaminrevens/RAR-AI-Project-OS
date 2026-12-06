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
