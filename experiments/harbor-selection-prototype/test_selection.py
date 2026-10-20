"""Statistical identities and execution-contract tests; no Harbor/API calls."""

import copy
import itertools
import math
from pathlib import Path
import tempfile
import unittest

from selection import digest, dispatch_manifest, make_plan, proposal, report, validate_manifest, validate_observation, validate_plan, write_new


def fixture(predictions=(0.1, 0.8, 0.3)):
    return {
        "schema_version": 1,
        "target": "fixed_task_attempt_bank_mean",
        "protocol": {"fixture": True, "harness": "synthetic-v1", "timeout_policy": "missing"},
        "history": {"artifact_sha256": "a" * 64, "predictor": "fixture-only", "target_labels_excluded": True},
        "cost_unit": "synthetic_units",
        "units": [{"unit_id": f"u{i}", "task_digest": digest({"task": i}), "attempt_id": "fixed-1", "prediction": p, "prior_cost": 1 + i, "harbor_task": {"path": f"fixture/u{i}"}} for i, p in enumerate(predictions)],
    }


def observations(plan, labels):
    selected = {draw["unit_id"] for draw in plan["draws"]}
    return [{"plan_id": plan["plan_id"], "unit_id": unit["unit_id"], "task_digest": unit["task_digest"], "protocol_sha256": plan["protocol_sha256"], "status": "completed", "reward": labels[i], "cost": unit["prior_cost"], "source_sha256": digest({"fixture_label": labels[i], "unit": i})} for i, unit in enumerate(plan["manifest"]["units"]) if unit["unit_id"] in selected]


class SelectionTests(unittest.TestCase):
    def test_exact_importance_identity_all_binary_banks(self):
        """Enumerate every 3-unit bank and every two-draw sequence, no MC."""
        bank = fixture()
        q = proposal(bank, "uncertainty", 0.2)
        plans = {}
        for seed in range(1000):
            plan = make_plan(bank, budget=2, seed=seed)
            key = tuple(int(draw["unit_id"][1:]) for draw in plan["draws"])
            plans[key] = plan
            if len(plans) == 9:
                break
        self.assertEqual(len(plans), 9)
        for labels in itertools.product((0, 1), repeat=3):
            expected = 0.0
            for i, j in itertools.product(range(3), repeat=2):
                plan = plans[(i, j)]
                estimate = report(plan, observations(plan, labels))["estimate"]
                expected += q[i] * q[j] * estimate
            self.assertAlmostEqual(expected, sum(labels) / 3)

    def test_exact_hoeffding_coverage(self):
        bank = fixture((0.2, 0.7))
        q = proposal(bank, "uncertainty", 0.2)
        p, budget, alpha = [0.2, 0.7], 8, 0.2
        low = min(-p[i] / (2 * q[i]) for i in range(2))
        high = max((1 - p[i]) / (2 * q[i]) for i in range(2))
        radius = (high - low) * math.sqrt(math.log(2 / alpha) / (2 * budget))
        for labels in itertools.product((0, 1), repeat=2):
            coverage = 0.0
            for draws in itertools.product(range(2), repeat=budget):
                estimate = sum(p) / 2 + sum((labels[i] - p[i]) / (2 * q[i]) for i in draws) / budget
                if abs(estimate - sum(labels) / 2) <= radius:
                    coverage += math.prod(q[i] for i in draws)
            self.assertGreaterEqual(coverage + 1e-12, 1 - alpha)

    def test_seed_and_order_reproducibility(self):
        a = make_plan(fixture(), budget=12, seed=2026)
        b = make_plan(fixture(), budget=12, seed=2026)
        self.assertEqual(a, b)
        validate_plan(a)
        self.assertNotEqual(a["plan_id"], make_plan(fixture(), budget=12, seed=2027)["plan_id"])

    def test_plan_immutability_and_reproduction_guard(self):
        plan = make_plan(fixture(), budget=6, seed=1)
        plan["draws"][0]["q"] = 0.8
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            validate_plan(plan)
        plan["plan_id"] = digest({k: v for k, v in plan.items() if k != "plan_id"})
        with self.assertRaisesRegex(ValueError, "reproduced"):
            validate_plan(plan)

    def test_completion_order_and_batch_size_do_not_change_estimate(self):
        a = make_plan(fixture(), budget=12, seed=8, batch_size=1)
        b = make_plan(fixture(), budget=12, seed=8, batch_size=3)
        self.assertEqual(a["draws"], b["draws"])
        obs = observations(a, [0, 1, 1])
        self.assertEqual(report(a, obs), report(a, list(reversed(obs))))
        self.assertEqual(report(a, obs)["estimate"], report(b, observations(b, [0, 1, 1]))["estimate"])

    def test_duplicates_reuse_outcome_and_cost_once(self):
        plan = make_plan(fixture(), budget=50, seed=9)
        dispatch = dispatch_manifest(plan)
        rows = [unit for batch in dispatch["batches"] for unit in batch]
        self.assertEqual(len(rows), 3)
        self.assertEqual(sum(len(row["draw_indices"]) for row in rows), 50)
        result = report(plan, observations(plan, [0, 1, 1]))
        self.assertEqual(result["n_cached_duplicate_draws"], 47)
        self.assertEqual(result["cost"]["known_observed_cost"], 6)
        self.assertEqual(result["bank_identification_interval"], [2 / 3, 2 / 3])
        self.assertEqual(result["census_mean_if_available"], 2 / 3)
        self.assertEqual(result["combined_interval"], [2 / 3, 2 / 3])

    def test_missing_outcome_fails_closed(self):
        plan = make_plan(fixture(), budget=20, seed=1)
        obs = observations(plan, [0, 1, 1])
        result = report(plan, obs[:-1])
        self.assertEqual(result["status"], "incomplete")
        self.assertIsNone(result["estimate"])
        self.assertIsNone(result["hoeffding_interval"])
        self.assertTrue(result["unresolved_units"])

    def test_errors_not_coerced_into_zeros(self):
        plan = make_plan(fixture(), budget=20, seed=1)
        obs = observations(plan, [0, 1, 1])
        obs[0].update(status="integration_error", reward=None)
        self.assertIsNone(report(plan, obs)["estimate"])
        obs[0]["reward"] = 0
        with self.assertRaisesRegex(ValueError, "not graded zeros"):
            report(plan, obs)

    def test_mismatched_protocol_task_and_unknown_unit_rejected(self):
        plan = make_plan(fixture(), budget=4, seed=4)
        obs = observations(plan, [0, 1, 1])[0]
        for field, value in (("protocol_sha256", "f" * 64), ("task_digest", "f" * 64), ("unit_id", "unknown")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_observation(plan, {**obs, field: value})

    def test_duplicate_observation_rejected(self):
        plan = make_plan(fixture(), budget=12, seed=1)
        obs = observations(plan, [0, 1, 1])
        with self.assertRaisesRegex(ValueError, "duplicate observation"):
            report(plan, obs + obs[:1])

    def test_invalid_rewards_rejected(self):
        plan = make_plan(fixture(), budget=2, seed=1)
        obs = observations(plan, [0, 1, 1])[0]
        for reward in (-1, 2, float("nan"), float("inf"), True, None):
            with self.subTest(reward=reward), self.assertRaises(ValueError):
                validate_observation(plan, {**obs, "reward": reward})

    def test_unit_identity_and_label_leakage_guard(self):
        bank = fixture()
        bank["units"].append(copy.deepcopy(bank["units"][0]))
        bank["units"][-1]["unit_id"] = "new-name-same-attempt"
        with self.assertRaisesRegex(ValueError, "duplicate"):
            validate_manifest(bank)
        bank = fixture()
        bank["units"][0]["reward"] = 1
        with self.assertRaisesRegex(ValueError, "exclude target labels"):
            validate_manifest(bank)
        bank = fixture()
        bank["history"]["target_labels_excluded"] = False
        with self.assertRaises(ValueError):
            validate_manifest(bank)

    def test_positive_proposals_and_endpoint_fallback(self):
        for policy in ("uniform", "uncertainty", "cost_heuristic"):
            q = proposal(fixture(), policy, 0.1)
            self.assertAlmostEqual(sum(q), 1)
            self.assertGreaterEqual(min(q), 0.1 / 3 - 1e-15)
        self.assertEqual(proposal(fixture((0, 1)), "uncertainty", 0.2), [0.5, 0.5])
        with self.assertRaises(ValueError):
            proposal(fixture(), "uncertainty", 0)

    def test_unknown_cost_preserved(self):
        bank = fixture()
        bank["units"][0]["prior_cost"] = None
        plan = make_plan(bank, budget=20, seed=1)
        obs = observations(plan, [0, 1, 1])
        result = report(plan, obs)
        self.assertIsNone(result["cost"]["expected_cost_from_prior_unique_cache"])
        self.assertEqual(result["cost"]["n_observations_missing_cost"], 1)
        with self.assertRaisesRegex(ValueError, "prior_cost"):
            proposal(bank, "cost_heuristic", 0.2)

    def test_single_unit_and_single_draw(self):
        plan = make_plan(fixture((0.8,)), budget=1, seed=8)
        result = report(plan, observations(plan, [0]))
        self.assertAlmostEqual(result["estimate"], 0)
        self.assertIsNone(result["iid_draw_standard_error_diagnostic"])
        self.assertEqual(result["cost"]["expected_unique_units"], 1)

    def test_files_cannot_be_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "plan.json"
            write_new(path, {"first": True})
            with self.assertRaises(FileExistsError):
                write_new(path, {"first": False})
            self.assertIn("true", path.read_text())


if __name__ == "__main__":
    unittest.main()
