import copy
from pathlib import Path
import unittest

from harbor_adapter import manifest_from_resolved_plan, observation_from_trial_result
from selection import make_plan, read_json, report


FIXTURE = Path(__file__).parent / "fixtures/harbor-schema"


class HarborAdapterTests(unittest.TestCase):
    def setUp(self):
        self.export = read_json(FIXTURE / "resolved-export.json")
        self.predictions = read_json(FIXTURE / "predictions.json")
        self.manifest = manifest_from_resolved_plan(self.export, self.predictions)
        self.plan = make_plan(self.manifest, budget=8, seed=1)
        self.result = read_json(FIXTURE / "trial-0-result.json")
        self.lock = read_json(FIXTURE / "trial-0-lock.json")

    def test_actual_schema_mapping_and_distinct_checksum_algorithms(self):
        obs = [observation_from_trial_result(self.plan, read_json(FIXTURE / f"trial-{i}-result.json"), read_json(FIXTURE / f"trial-{i}-lock.json")) for i in range(2)]
        self.assertNotEqual(self.result["task_checksum"], obs[0]["task_digest"])
        self.assertEqual(report(self.plan, obs)["census_mean_if_available"], .5)
        self.assertEqual(report(self.plan, obs)["cost"]["known_observed_cost"], .04)

    def test_reject_changed_source_version_schema_and_retry_policy(self):
        for field, value in (("schema_version", 99), ("retry", {"max_retries": 1}), ("harbor", {"git_commit_hash": "f" * 40})):
            export = copy.deepcopy(self.export)
            export["job_lock"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                manifest_from_resolved_plan(export, self.predictions)

    def test_reject_mutated_task_config_model_and_agent_version(self):
        result = copy.deepcopy(self.result)
        result["config"]["timeout_multiplier"] = 2
        with self.assertRaisesRegex(ValueError, "binding"):
            observation_from_trial_result(self.plan, result, self.lock)
        lock = copy.deepcopy(self.lock)
        lock["task"]["digest"] = "sha256:" + "f" * 64
        with self.assertRaisesRegex(ValueError, "binding"):
            observation_from_trial_result(self.plan, self.result, lock)
        for field, value in (("version", "changed"), ("model_info", {"name": "different"})):
            result = copy.deepcopy(self.result)
            result["agent_info"][field] = value
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "agent/model/version"):
                observation_from_trial_result(self.plan, result, self.lock)

    def test_fail_closed_on_timeout_and_missing_rewards(self):
        result = copy.deepcopy(self.result)
        result["exception_info"] = {"exception_type": "AgentTimeoutError"}
        observation = observation_from_trial_result(self.plan, result, self.lock)
        self.assertEqual(observation["status"], "timeout")
        self.assertIsNone(observation["reward"])
        result = copy.deepcopy(self.result)
        result["verifier_result"] = None
        with self.assertRaisesRegex(ValueError, "no declared reward"):
            observation_from_trial_result(self.plan, result, self.lock)

    def test_reject_row_misalignment_and_env_values(self):
        export = copy.deepcopy(self.export)
        export["job_lock"]["trials"].reverse()
        with self.assertRaisesRegex(ValueError, "path"):
            manifest_from_resolved_plan(export, self.predictions)
        export = copy.deepcopy(self.export)
        export["trial_configs"][0]["agent"]["env"] = {"SYNTHETIC_KEY": "fixture-value"}
        with self.assertRaisesRegex(ValueError, "env-bearing"):
            manifest_from_resolved_plan(export, self.predictions)

    def test_persisted_lock_null_omission_and_task_id_guard(self):
        # In-memory model dumps can contain null fields; on-disk lock.json
        # uses exclude_none=True at the inspected Harbor source pin.
        export = copy.deepcopy(self.export)
        for lock in export["job_lock"]["trials"]:
            lock["source_trial"] = None
            lock["agent"]["import_path"] = None
        manifest = manifest_from_resolved_plan(export, self.predictions)
        plan = make_plan(manifest, budget=8, seed=1)
        observation_from_trial_result(plan, self.result, self.lock)
        result = copy.deepcopy(self.result)
        result["task_id"]["path"] = "/wrong-task"
        with self.assertRaisesRegex(ValueError, "task_id"):
            observation_from_trial_result(plan, result, self.lock)


if __name__ == "__main__":
    unittest.main()
