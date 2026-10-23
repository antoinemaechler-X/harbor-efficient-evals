"""Offline checks for collect.py using synthetic Harbor results."""
import csv
import json
import tempfile
import unittest
from pathlib import Path

from collect import collect


def write_trial(jobs, job, trial, task, reward, exception=None, started="2026-10-20T10:00:00",
                model="openrouter/qwen/qwen3.8-flash", effort=None, agent_timeout=None,
                agent="terminus-2", cost=0.0):
    path = jobs / job / trial
    path.mkdir(parents=True)
    (jobs / job / "config.json").write_text(json.dumps(
        {"datasets": [{"name": "terminal-bench/terminal-bench-2-1", "ref": "6"}]}))
    kwargs = {"reasoning_effort": effort} if effort else {}
    (path / "result.json").write_text(json.dumps({
        "task_name": f"terminal-bench/{task}", "task_checksum": "abc",
        "source": "terminal-bench/terminal-bench-2-1",
        "config": {"agent": {"name": agent, "model_name": model, "kwargs": kwargs},
                   "timeout_multiplier": 1.0, "agent_timeout_multiplier": agent_timeout},
        "agent_info": {"version": "2.0.0"},
        "verifier_result": None if reward is None else {"rewards": {"reward": reward}},
        "exception_info": exception and {"exception_type": exception},
        "agent_result": {"n_input_tokens": 100, "cost_usd": cost},
        "started_at": started, "finished_at": started,
    }))


def read(path):
    with path.open() as stream:
        return list(csv.reader(stream))


TABLE = "benchmarks/terminal-bench__terminal-bench-2-1.csv"


class CollectTest(unittest.TestCase):
    def test_tables_count_unscored_as_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            jobs, out = Path(tmp) / "jobs", Path(tmp) / "out"
            write_trial(jobs, "j1", "fix-git__a", "fix-git", 1.0, cost=0.5)
            write_trial(jobs, "j1", "regex__a", "regex", None, "ApiRateLimitError", cost=0.25)
            write_trial(jobs, "j2", "fix-git__b", "fix-git", 0.0, model="openrouter/openai/gpt-6-luna",
                        effort="medium")
            write_trial(jobs, "j2", "regex__b", "regex", 1.0, model="openrouter/openai/gpt-6-luna",
                        effort="medium")
            write_trial(jobs, "j3", "fix-git__c", "fix-git", 1.0, model=None, agent="oracle")
            rows = collect(jobs, out)

            self.assertEqual(len(rows), 5)
            self.assertEqual(read(out / TABLE), [
                ["task", "openrouter/openai/gpt-6-luna@medium", "openrouter/qwen/qwen3.8-flash"],
                ["fix-git", "0.0", "1.0"],
                ["regex", "1.0", "0.0"],
            ])
            summary = read(out / "summary.csv")
            self.assertEqual(summary[0], ["benchmark", "model", "score", "passed", "tasks",
                                          "unscored_as_zero", "cost_usd"])
            self.assertIn(["terminal-bench/terminal-bench-2-1", "openrouter/qwen/qwen3.8-flash",
                           "0.5", "1.0", "2", "1", "0.75"], summary)
            self.assertEqual(len(summary), 3)  # header + two models, oracle left out

    def test_longer_rerun_replaces_timeouts(self):
        with tempfile.TemporaryDirectory() as tmp:
            jobs, out = Path(tmp) / "jobs", Path(tmp) / "out"
            write_trial(jobs, "j1", "fix-git__a", "fix-git", 0.0, "AgentTimeoutError")
            write_trial(jobs, "j1", "sqlite__a", "sqlite", 0.0, "AgentTimeoutError")
            write_trial(jobs, "j1", "regex__a", "regex", 1.0)
            write_trial(jobs, "j2", "fix-git__b", "fix-git", 1.0, started="2026-10-20T12:00:00",
                        agent_timeout=4.0)
            rows = collect(jobs, out)

            status = {(r["task"], r["timeout_multiplier"]): r["status"] for r in rows}
            self.assertEqual(status, {("fix-git", 1.0): "replaced", ("fix-git", 4.0): "scored",
                                      ("regex", 1.0): "scored", ("sqlite", 1.0): "scored"})
            self.assertEqual(read(out / TABLE)[1:], [["fix-git", "1.0"], ["regex", "1.0"], ["sqlite", "0.0"]])

    def test_errored_rerun_keeps_timeout(self):
        with tempfile.TemporaryDirectory() as tmp:
            jobs, out = Path(tmp) / "jobs", Path(tmp) / "out"
            write_trial(jobs, "j1", "fix-git__a", "fix-git", 0.0, "AgentTimeoutError")
            write_trial(jobs, "j2", "fix-git__b", "fix-git", None, "RuntimeError",
                        started="2026-10-20T12:00:00", agent_timeout=4.0)
            rows = collect(jobs, out)

            self.assertEqual([r["status"] for r in rows], ["scored", "error"])
            self.assertEqual(read(out / TABLE)[1], ["fix-git", "0.0"])

    def test_removes_stale_tables(self):
        with tempfile.TemporaryDirectory() as tmp:
            jobs, out = Path(tmp) / "jobs", Path(tmp) / "out"
            (out / "benchmarks").mkdir(parents=True)
            (out / "benchmarks/old-dataset.csv").write_text("task\n")
            write_trial(jobs, "j1", "fix-git__a", "fix-git", 1.0)
            collect(jobs, out)
            self.assertEqual([p.name for p in (out / "benchmarks").iterdir()],
                             ["terminal-bench__terminal-bench-2-1.csv"])

    def test_empty_jobs_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(collect(Path(tmp) / "jobs", Path(tmp) / "out"), [])


if __name__ == "__main__":
    unittest.main()
