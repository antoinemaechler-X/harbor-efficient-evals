import sys
import tempfile
import unittest
from pathlib import Path

from evaluate import BENCHMARKS, ROOT, select_history

sys.path.insert(0, str(ROOT / "experiments/single-run-history-estimator"))
from evaluation.worker import job_config


class EvaluationTest(unittest.TestCase):
    def test_benchmark_and_target_filter_match_the_original_gptoss_history(self):
        model = "openrouter/openai/gpt-oss-20b"
        matrix = ROOT / "data/harbor-history.csv"
        gpqa = select_history(matrix, "gpqa-diamond", model)
        self.assertEqual((len(gpqa["tasks"]), len(gpqa["models"])), (198, 7))
        self.assertFalse(any(name.partition("@")[0] == model for name in gpqa["models"]))
        skills = select_history(matrix, "skillsbench", model)
        self.assertEqual((len(skills["tasks"]), len(skills["models"])), (87, 6))

    def test_invalid_history_is_rejected_before_provisioning(self):
        for rows in [
            "gpqa-diamond,0,1\ngpqa-diamond,0,0",
            "gpqa-diamond,0,nan",
            "gpqa-diamond,0,1\ngpqa-diamond,1,",
            "skillsbench,0,1",
        ]:
            with self.subTest(rows=rows), tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / "history.csv"
                path.write_text(f"benchmark,task,previous\n{rows}\n")
                with self.assertRaises(ValueError):
                    select_history(path, "gpqa-diamond", "openrouter/openai/gpt-oss-20b")

    def test_harbor_job_is_restricted_to_the_drawn_tasks(self):
        for name, settings in BENCHMARKS.items():
            with self.subTest(name=name):
                job = job_config(
                    {"model": "openrouter/openai/gpt-oss-20b", "dataset": settings}, ["a", "b"]
                )
                if "tasks" in job:
                    self.assertEqual([Path(t["path"]).name for t in job["tasks"]], ["a", "b"])
                    self.assertTrue(all(t["git_commit_id"] == settings["commit"] for t in job["tasks"]))
                else:
                    self.assertEqual(job["datasets"][0]["ref"], settings["ref"])
                    self.assertEqual(
                        job["datasets"][0]["task_names"], [settings["prefix"] + t for t in ["a", "b"]]
                    )


class WorkerTest(unittest.TestCase):
    def test_polyglot_cpp_build_failure_vs_missing_verifier(self):
        import json
        from evaluation.worker import graded_trial

        with tempfile.TemporaryDirectory() as folder:
            trial = Path(folder)
            record = trial / "result.json"
            record.write_text(
                json.dumps(
                    {
                        "task_name": "polyglot_cpp_example",
                        "exception_info": {"exception_type": "RewardFileNotFoundError"},
                    }
                )
            )
            self.assertIsNone(graded_trial(record, "aider-polyglot")[1])
            (trial / "verifier").mkdir()
            (trial / "verifier/test-stdout.txt").write_text("test.cpp:14:2: error: no matching function")
            grade = graded_trial(record, "aider-polyglot")[1]
            self.assertEqual((grade["reward"], grade["exception"]), (0, "CppBuildFailure"))

    def test_partial_final_batch_and_ungraded_trials(self):
        from contextlib import chdir
        import json
        import os
        from subprocess import CompletedProcess
        from unittest.mock import patch
        from evaluation import worker

        for fail in [False, True]:
            with self.subTest(fail=fail), tempfile.TemporaryDirectory() as folder, chdir(folder):
                Path("config.json").write_text(
                    json.dumps(
                        {
                            "dataset": BENCHMARKS["gpqa-diamond"],
                            "model": "openrouter/openai/gpt-oss-20b",
                            "tasks": 3,
                            "batch_size": 2,
                            "seed": 34,
                        }
                    )
                )
                Path("history.json").write_text(
                    json.dumps(
                        {
                            "tasks": ["0", "1", "2", "3"],
                            "scores": [[1, 1, 0, 0], [1, 0, 1, 0]],
                        }
                    )
                )
                Path("openrouter.key").write_text("test-only")

                def harbor(command):
                    cfg = json.loads(Path(command[command.index("-c") + 1]).read_text())
                    for task in cfg["tasks"]:
                        name = Path(task["path"]).name
                        record = Path("results") / command[-1] / name / "result.json"
                        record.parent.mkdir(parents=True)
                        record.write_text(
                            json.dumps(
                                {
                                    "task_name": name,
                                    "verifier_result": {"rewards": {"reward": 1}},
                                    "exception_info": {"exception_type": "EnvironmentSetupError"}
                                    if fail
                                    else None,
                                }
                            )
                        )
                    return CompletedProcess(command, 0)

                with patch.dict(os.environ), patch.object(worker.subprocess, "run", side_effect=harbor):
                    if fail:
                        with self.assertRaises(SystemExit):
                            worker.main()
                        self.assertFalse(Path("results/checkpoints.jsonl").exists())
                    else:
                        worker.main()
                        logs = [
                            json.loads(line)
                            for line in Path("results/checkpoints.jsonl").read_text().splitlines()
                        ]
                        self.assertEqual([row["n"] for row in logs], [2, 3])
                        self.assertEqual(len(set(logs[0]["tasks"] + logs[1]["tasks"])), 3)
                        # Reconstruct the first checkpoint, then dispatch only the unfinished batch.
                        checkpoint = Path("results/checkpoints.jsonl")
                        lines = checkpoint.read_text().splitlines(keepends=True)
                        checkpoint.write_text(lines[0])
                        Path("results/batch-001").rename("results/prior-batch-001")
                        Path("results/batch-001.json").rename("results/prior-batch-001.json")
                        with patch.object(worker.subprocess, "run", side_effect=harbor) as resumed:
                            worker.main()
                        self.assertEqual(resumed.call_count, 1)
                        self.assertEqual(checkpoint.read_text(), "".join(lines))
