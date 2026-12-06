import unittest
from datetime import datetime, timezone
from rar_os.services.ai_resources import DEFAULT_MODELS, recommend

NOW = datetime(2026, 12, 6, 6, 0, tzinfo=timezone.utc)
STAMP = "2026-12-06T06:00:00Z"
MODELS = [dict(m, included=True) for m in DEFAULT_MODELS]


def meters(short, weekly, stamp=STAMP):
    return {"short": {"remaining": short, "observed_utc": stamp},
            "weekly": {"remaining": weekly, "observed_utc": stamp}}


class ResourceTests(unittest.TestCase):
    def decide(self, obs, **kw):
        return recommend(["architecture"], "standard", obs, now=NOW, models=MODELS, **kw)

    def test_real_scenario(self):
        r = self.decide({"antigravity-gemini": meters(3, 76), "antigravity-claude-gpt": meters(0, 50)})
        self.assertEqual(r["status"], "HOLD")
        self.assertIsNone(r["recommended"])
        self.assertEqual(r["fallbacks"], [])
        self.assertTrue(r["checkpoint_required"])
        self.assertFalse(r["switch_authorized"])
        self.assertEqual([m["remaining"] for m in r["models"][:3]], [3, 3, 3])

    def test_fresh_alternative(self):
        r = self.decide({"chatgpt-separate": meters(80, 70)})
        self.assertEqual(r["recommended"], "chatgpt")
        self.assertFalse(r["release_authorized"])

    def test_weekly_limit(self):
        self.assertIsNone(self.decide({"chatgpt-separate": meters(90, 3)})["recommended"])

    def test_stale_future_and_unknown(self):
        for stamp in ("2026-12-06T05:00:00Z", "2026-12-06T06:01:00Z"):
            self.assertIsNone(self.decide({"chatgpt-separate": meters(100, 100, stamp)})["recommended"])
        self.assertIsNone(self.decide({"chatgpt-separate": meters(None, 100)})["recommended"])
        self.assertIsNone(self.decide({"chatgpt-separate": {"weekly": meters(100, 100)["weekly"]}})["recommended"])

    def test_cost_confirmation_required(self):
        r = recommend(["architecture"], "standard", {"chatgpt-separate": meters(100, 100)}, now=NOW)
        self.assertIsNone(r["recommended"])

    def test_conflict(self):
        self.assertIsNone(self.decide({"chatgpt-separate": meters(100, 100)}, conflict=True)["recommended"])

    def test_invalid_meter(self):
        for bad in (True, -1, 101, "95", 1.5):
            with self.assertRaises(ValueError):
                self.decide({"chatgpt-separate": meters(bad, 100)})

    def test_lightest_suitable_and_shared(self):
        r = recommend(["content"], "standard", {"antigravity-gemini": meters(90, 80)}, models=MODELS, now=NOW)
        self.assertEqual(r["recommended"], "gemini-hydrogen")
        self.assertEqual(r["subagent_budget"], 0)
        self.assertFalse(r["turbo_recommended"])

    def test_critical_cannot_use_light(self):
        r = recommend(["content"], "critical", {"antigravity-gemini": meters(90, 80)}, models=MODELS, now=NOW)
        self.assertEqual(r["recommended"], "gemini-neon")

    def test_new_provider(self):
        model = {"id": "future-model", "pool": "future-pool", "tier": "advanced", "included": True}
        r = recommend(["security"], "high", {"future-pool": meters(80, 80)}, models=[model], now=NOW)
        self.assertEqual(r["recommended"], "future-model")

    def test_unknown_fields_rejected(self):
        with self.assertRaises(ValueError):
            self.decide({"chatgpt-separate": {"short": {"remaining": 80, "observed_utc": STAMP, "extra": "x"}}})


if __name__ == "__main__":
    unittest.main()
