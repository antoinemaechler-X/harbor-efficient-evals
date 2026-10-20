"""Offline policy parity, assignment ordering, and finite-bank inference checks."""
import argparse
import itertools
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

import batch10_study as study
from batched_faq import replay, selection_distribution


class Batch10StudyTests(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(47)
        self.U = rng.normal(size=(6, 2))
        self.V = rng.normal(size=(17, 2))
        self.cov = np.cov(self.U, rowvar=False)
        self.y = rng.integers(0, 2, size=17)
        self.B, self.R, self.seed = 23, 13, 761
        self.uniforms = np.random.default_rng(self.seed).random((self.R, self.B))

    def run_policy(self, method, y=None):
        return study.replay_method(self.y if y is None else y, self.U, self.V, self.cov,
                                   self.B, self.uniforms, method)

    def test_separated_components_match_existing_policy(self):
        means = np.repeat(self.U.mean(axis=0)[None], self.R, axis=0)
        cov = np.repeat(self.cov[None], self.R, axis=0)
        p, oracle, active = study.state_components(self.V, means, cov)
        for step in (0, 1, 9, 10, 15, 22):
            expected_p, expected_q = selection_distribution(self.V, means, cov, step, self.B)
            np.testing.assert_array_equal(p, expected_p)
            np.testing.assert_array_equal(study.scheduled_proposal(oracle, active, step, self.B), expected_q)

    def test_existing_baselines_match_every_draw_and_correction(self):
        configs = {
            "uniform_with_replacement": dict(batch_size=self.B, uniform=True),
            "frozen_prediction_uniform": dict(batch_size=self.B, prediction_uniform=True, adapt=False),
            "faq_sequential": dict(batch_size=1),
            "faq_batch10_scheduled": dict(batch_size=10, schedule_within_batch=True),
            "faq_preplanned_initial": dict(batch_size=self.B, adapt=False),
            "faq_preplanned_scheduled": dict(batch_size=self.B, adapt=False, schedule_within_batch=True),
        }
        for method, config in configs.items():
            with self.subTest(method=method):
                expected, raw = replay(self.y, np.ones(len(self.y)), self.U, self.V, self.cov,
                                       budget=self.B, repetitions=self.R, seed=self.seed, **config)
                result, diagnostics = self.run_policy(method)
                np.testing.assert_array_equal(diagnostics["draw_indices"], raw["draw_indices"])
                np.testing.assert_array_equal(diagnostics["phi"], raw["phi"])
                np.testing.assert_array_equal(result["estimate"], raw["estimates"])
                summary = study.summarize(result, self.y.mean())
                self.assertEqual(summary["rmse"], expected["rmse"])
                self.assertEqual(summary["eq9_coverage"], expected["normal_eq9_coverage"])
                self.assertEqual(summary["eq9_negative_fraction"], expected["eq9_negative_fraction"])

    def test_assignments_do_not_read_labels_in_the_same_batch(self):
        for method in study.METHODS:
            a, raw_a = self.run_policy(method)
            b, raw_b = self.run_policy(method, 1-self.y)
            frozen = 1 if method == "faq_sequential" else (10 if "batch10" in method else self.B)
            np.testing.assert_array_equal(raw_a["draw_indices"][:, :frozen], raw_b["draw_indices"][:, :frozen])
            np.testing.assert_array_equal(raw_a["selected_q"][:, :frozen], raw_b["selected_q"][:, :frozen])
            np.testing.assert_array_equal(a["estimate"], raw_a["phi"].mean(axis=1))
            self.assertTrue(np.all((raw_a["selected_q"] >= .1/len(self.y)) & (raw_a["selected_q"] <= 1)))

    def test_warmup_is_uniform_and_retained_in_estimator(self):
        result, raw = self.run_policy("faq_batch10_warm10")
        np.testing.assert_array_equal(raw["selected_q"][:, :10], np.full((self.R, 10), 1/len(self.y)))
        np.testing.assert_array_equal(raw["draw_indices"][:, :10], np.floor(self.uniforms[:, :10]*len(self.y)))
        p = study.sigmoid(self.U.mean(axis=0) @ self.V.T)
        expected = p.mean() + self.y[raw["draw_indices"][:, :10]] - p[raw["draw_indices"][:, :10]]
        np.testing.assert_allclose(raw["phi"][:, :10], expected, atol=1e-15)
        np.testing.assert_allclose(result["estimate"], raw["phi"].sum(axis=1)/self.B, atol=0)
        self.assertTrue(np.any(np.abs(result["estimate"]-raw["phi"][:, 10:].mean(axis=1)) > 1e-6))

    def test_covariance_sensitivity_retains_historical_mean(self):
        result, raw = self.run_policy("faq_batch10_cov4")
        means = np.repeat(self.U.mean(axis=0)[None], self.R, axis=0)
        cov = np.repeat((4*self.cov)[None], self.R, axis=0)
        p, q = selection_distribution(self.V, means, cov, 0, self.B)
        indices = raw["draw_indices"][:, 0]
        expected = p.mean(axis=1)+(self.y[indices]-p[np.arange(self.R), indices])/(len(self.y)*q[np.arange(self.R), indices])
        np.testing.assert_array_equal(raw["phi"][:, 0], expected)
        self.assertTrue(np.isfinite(result["estimate"]).all())

    def test_exact_adaptive_batch10_plus_one_enumeration(self):
        # Every one of 2^11 paths, including a final draw after ten outcomes
        # update the state. Endpoint uniforms realize each desired path; its
        # actual adaptive path probability supplies the exact expectation.
        paths = np.array(list(itertools.product((0, 1), repeat=11)), dtype=int)
        U = np.array([[-.8], [.3], [.9]])
        V = np.array([[-1.2], [.7]])
        covariance = np.atleast_2d(np.cov(U, rowvar=False))
        draws = np.where(paths == 0, 0., np.nextafter(1., 0.))
        for bank in itertools.product((0., 1.), repeat=2):
            y = np.array(bank)
            for method in ("faq_batch10_scheduled", "faq_batch10_warm10", "faq_batch10_cov4"):
                with self.subTest(bank=bank, method=method):
                    result, raw = study.replay_method(y, U, V, covariance, 11, draws, method)
                    np.testing.assert_array_equal(raw["draw_indices"], paths)
                    mass = raw["selected_q"].prod(axis=1)
                    self.assertAlmostEqual(mass.sum(), 1., places=13)
                    self.assertAlmostEqual(mass @ result["estimate"], y.mean(), places=13)
                    variance = mass @ (result["estimate"]-y.mean())**2
                    self.assertAlmostEqual(mass @ result["increment_variance"], variance, places=13)
                    covered = (result["robust_lower"] <= y.mean()) & (y.mean() <= result["robust_upper"])
                    self.assertGreaterEqual(float(mass @ covered), .95-1e-13)

    def test_conditional_hoeffding_exponential_and_range(self):
        # Verify one-step exponential inequality independently of replay on
        # highly unequal proposals and nonconstant predictions.
        rng = np.random.default_rng(1001)
        for _ in range(50):
            p = rng.random(7)
            q = rng.dirichlet(np.full(7, .5))*.9+.1/7
            y = rng.integers(0, 2, 7)
            phi = p.mean()+(y-p)/(7*q)
            width = np.max((1-p)/(7*q))+np.max(p/(7*q))
            self.assertLessEqual(np.ptp(phi), width+1e-12)
            self.assertAlmostEqual(q @ phi, y.mean(), places=13)
            for lam in (.01, .1, 1., 3.):
                for sign in (-1., 1.):
                    mgf = q @ np.exp(sign*lam*(phi-y.mean())-lam*lam*width*width/8)
                    self.assertLessEqual(mgf, 1.+1e-12)

    def test_fixed_lambda_and_uniform_support_width(self):
        result, _ = self.run_policy("uniform_with_replacement")
        np.testing.assert_array_equal(result["support_width_squared_sum"], np.full(self.R, self.B))
        B, W = 100, np.array([100., 400., 1600.])
        lo, hi, radius = study.fixed_lambda_interval(np.full(3, .5), W, B)
        lam = np.sqrt(8*np.log(40)/(4*B))
        np.testing.assert_array_equal(radius, np.log(40)/(lam*B)+lam*W/(8*B))
        self.assertTrue(np.all(np.diff(radius) > 0))
        self.assertTrue(np.all((lo >= 0) & (hi <= 1)))
        for bad in (-1., np.nan, np.inf):
            with self.assertRaises(ValueError):
                study.fixed_lambda_interval(np.array([.5]), np.array([bad]), B)

    def test_invalid_inputs_and_no_mutation(self):
        U, V, cov, u = [x.copy() for x in (self.U, self.V, self.cov, self.uniforms)]
        self.run_policy("faq_batch10_cov4")
        for actual, expected in zip((self.U, self.V, self.cov, self.uniforms), (U, V, cov, u)):
            np.testing.assert_array_equal(actual, expected)
        for target, factors, random in ((self.y[:-1], V, u), (self.y, V[:-1], u), (self.y, V, np.ones_like(u))):
            with self.assertRaises(ValueError):
                study.replay_method(target, U, factors, cov, self.B, random, "faq_sequential")

    def test_paired_difference_uses_same_replicate(self):
        results = {"uniform_with_replacement": {"error": np.array([1., 2., 3.]), "distinct_labels": np.array([2, 2, 3])},
                   "frozen_prediction_uniform": {"error": np.array([2., 2., 2.]), "distinct_labels": np.array([2, 2, 3])}}
        row = study.paired_rows(results, "target", 3)[1]
        expected = np.array([3., 0., -5.])
        self.assertEqual(row["paired_mse_difference"], expected.mean())
        self.assertEqual(row["paired_mse_difference_mc_se"], expected.std(ddof=1)/np.sqrt(3))

    def test_protocol_is_written_before_first_fit_and_existing_output_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)/"run"
            args = argparse.Namespace(output=output, repetitions=2, budgets=[20], methods=list(study.METHODS), targets=None, seed=20261012)
            with patch.object(study, "frozen_inputs", return_value=(["task"], ["a", "b"], np.zeros((1, 2)), ["b"], {})), patch.object(study, "fit_factors", side_effect=RuntimeError("planned test interruption")):
                with self.assertRaisesRegex(RuntimeError, "planned test interruption"):
                    study.run(args)
            protocol = json.loads((output/"planned_manifest.json").read_text())
            self.assertEqual(protocol["status"], "planned_before_fit_or_replay")
            self.assertEqual(protocol["histories"]["b"], ["a"])
            self.assertFalse((output/"completion.json").exists())
            with self.assertRaises(FileExistsError):
                study.run(args)


if __name__ == "__main__":
    unittest.main()
