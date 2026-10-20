import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("deepswe_extract", Path(__file__).with_name("extract.py"))
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class OutcomeContractTests(unittest.TestCase):
    def test_explicit_fail_preserves_missing_raw_reward(self):
        row = dict(included_in_score=True, outcome="fail", reward=None,
                   score_value=None, passed=False)
        self.assertEqual(audit.declared_score(row), 0)
        self.assertIsNone(row["reward"])

    def test_errors_are_not_zero_filled(self):
        self.assertIsNone(audit.declared_score(dict(included_in_score=False,
                                                   outcome="excluded_error", reward=None)))
        with self.assertRaises(ValueError):
            audit.declared_score(dict(included_in_score=True, outcome="unknown", reward=None))

    def test_contradictory_native_grade_rejected(self):
        with self.assertRaises(ValueError):
            audit.declared_score(dict(included_in_score=True, outcome="fail", reward=1))

    def test_completed_output_is_immutable(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(FileExistsError):
                audit.write_outputs(Path(directory), [], {}, {}, [])

    def test_complete_cohort_requires_each_task_four_times(self):
        rows = []
        for config, ns in [("balanced", [4, 4]), ("unequal", [3, 5])]:
            for task, n in zip(["a", "b"], ns):
                for i in range(n):
                    rows.append(dict(trial_name=f"{config}-{task}-{i}", task_name=task,
                                     config=config, source="deep-swe", eval_scope="full",
                                     model=config, provider="p", harness="h", reasoning_effort="high",
                                     metrics_source="trial_summary", included_in_score=True,
                                     outcome="pass", passed=True, score_value=1, reward=1,
                                     started_at=str(i), agent_duration_seconds=1))
        board = {"rows": [dict(config=c, n_attempted=8, n_passed=8, pass_rate=1)
                           for c in ["balanced", "unequal"]]}
        result = audit.normalize(rows, board, ["a", "b"])
        self.assertEqual(result[4], ["balanced"])
        with self.assertRaises(ValueError):
            audit.normalize(rows + rows[:1], board)


if __name__ == "__main__":
    unittest.main()
