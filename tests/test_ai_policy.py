import unittest
from datetime import datetime, timezone
from rar_os.services.ai_resources import DEFAULT_MODELS, recommend, parse_input
from rar_os.services.ai_policy import roadmap_readiness

NOW = datetime(2026, 12, 6, 6, 0, tzinfo=timezone.utc)
MODELS = [dict(m, included=True) for m in DEFAULT_MODELS]


def meter(value):
    return {w: {"remaining": value, "observed_utc": "2026-12-06T06:00:00Z"} for w in ("short", "weekly")}


def decide(categories, risk="standard", **kw):
    obs = kw.pop("observations", {m["pool"]: meter(95) for m in MODELS})
    return recommend(categories, risk, obs, models=MODELS, now=NOW, **kw)


class PolicyTests(unittest.TestCase):
    def test_task_preferences(self):
        self.assertEqual(decide(["architecture"])["recommended"], "chatgpt")
        self.assertEqual(decide(["security"])["recommended"], "claude-opus")
        self.assertEqual(decide(["debug"])["recommended"], "gemini-carbon")
        self.assertEqual(decide(["development"], policy={"minimum_effort": "advanced"})["recommended"], "gemini-neon")

    def test_custom_preferences_and_effort_floor(self):
        r = decide(["architecture"], policy={"preferences": {"architecture": ["codex"]}, "minimum_effort": "light"})
        self.assertEqual(r["recommended"], "codex")
        self.assertEqual(r["effort"], "advanced")

    def test_distinct_pools(self):
        r = decide(["content"])
        self.assertEqual(r["recommended"], "gemini-hydrogen")
        self.assertEqual(set(r["same_pool_alternatives"]), {"gemini-carbon", "gemini-neon"})
        self.assertFalse(set(r["fallbacks"]) & set(r["same_pool_alternatives"]))
        pools = {m["id"]: m["pool"] for m in r["models"]}
        self.assertEqual(len(r["fallbacks"]), len({pools[m] for m in r["fallbacks"]}))

    def test_low_quota_and_hold_budget(self):
        r = decide(["architecture"], observations={"chatgpt-separate": meter(45)})
        self.assertTrue(r["checkpoint_required"])
        self.assertEqual(r["context_budget_bytes"], 8000)
        hold = decide(["architecture"], observations={"chatgpt-separate": meter(3)}, policy={"review_slots": 2, "allow_high_resource": True})
        self.assertEqual(hold["status"], "HOLD")
        self.assertEqual(hold["context_budget_bytes"], 4000)
        self.assertEqual(hold["subagent_budget"], 0)
        self.assertFalse(hold["turbo_recommended"])

    def test_opt_in_reviews_and_high_resource(self):
        r = decide(["architecture"], policy={"review_slots": 2, "allow_high_resource": True, "context_limit_bytes": 12000})
        self.assertEqual(r["subagent_budget"], 2)
        self.assertEqual(len(r["review_candidates"]), 2)
        self.assertTrue(r["turbo_recommended"])
        self.assertEqual(r["context_budget_bytes"], 12000)
        self.assertTrue(r["review_only"])
        self.assertFalse(r["switch_authorized"])
        self.assertFalse(r["release_authorized"])
        self.assertEqual(r["execution"], "NOT_RUN")
        self.assertEqual(decide(["architecture"])["subagent_budget"], 0)

    def test_no_parallel_review_for_shared_pool(self):
        r = decide(["development"], "high", observations={"antigravity-gemini": meter(95)}, policy={"review_slots": 2})
        self.assertEqual(r["subagent_budget"], 0)

    def test_policy_validation(self):
        for policy in ({"review_slots": True}, {"review_slots": 3}, {"allow_high_resource": 1}, {"context_limit_bytes": 999}, {"preferences": {"debug": ["codex", "codex"]}}, {"extra": 1}):
            with self.subTest(policy=policy), self.assertRaises(ValueError):
                decide(["debug"], policy=policy)
        self.assertIn("policy", parse_input(b'{"observations":{},"policy":{}}'))

    def test_roadmap_ready_and_fail_closed(self):
        p = {"head": "a" * 40, "dirty": False, "nodes": [{"id": "T1", "status": "NOT_STARTED", "unmet_dependencies": []}], "ready_frontier": {"ready_nodes": ["T1"]}}
        self.assertEqual(roadmap_readiness(p, "T1", "a" * 40), "READY_FOR_REVIEW")
        self.assertEqual(roadmap_readiness(p, None, "a" * 40), "NODE_REQUIRED")
        self.assertEqual(roadmap_readiness(p, "T1", "b" * 40), "PROJECTION_UNVERIFIED")
        p["nodes"][0]["status"] = "ACTIVE"
        status = roadmap_readiness(p, "T1", "a" * 40)
        self.assertEqual(status, "EXISTING_WORK_OR_REVIEW")
        self.assertEqual(decide(["debug"], readiness=status)["status"], "HOLD")
        p["nodes"][0].update(status="NOT_STARTED", unmet_dependencies=["T0"])
        self.assertEqual(roadmap_readiness(p, "T1", "a" * 40), "DEPENDENCIES_UNVERIFIED")
        self.assertEqual(roadmap_readiness(None, "T1", "a" * 40), "NODE_UNAVAILABLE")
        self.assertEqual(roadmap_readiness(None, None, "a" * 40), "NOT_CONFIGURED")
