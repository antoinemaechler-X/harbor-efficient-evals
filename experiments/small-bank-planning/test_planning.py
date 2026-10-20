import itertools
import math
import statistics
import unittest

from planning import complete_cohort_example, miss_all_changes, stochastic_score_variance


class PlanningTests(unittest.TestCase):
    def test_stochastic_variance_against_joint_enumeration(self):
        p = [.1, .4, .85]
        m = [.8, .2, .1]  # Deliberately inaccurate, fixed before outcomes.
        for n in (1, 2, 3):
            for repeats in (1, 2):
                expectation = 0.0
                variance = 0.0
                mass_total = 0.0
                target = statistics.mean(p)
                for chosen in itertools.combinations(range(len(p)), n):
                    for bits in itertools.product((0, 1), repeat=n * repeats):
                        mass = 1 / math.comb(len(p), n)
                        residuals = []
                        for j, i in enumerate(chosen):
                            outcomes = bits[j * repeats:(j + 1) * repeats]
                            mass *= math.prod(p[i] if y else 1 - p[i] for y in outcomes)
                            residuals.append(statistics.mean(outcomes) - m[i])
                        estimate = statistics.mean(m) + statistics.mean(residuals)
                        mass_total += mass
                        expectation += mass * estimate
                        variance += mass * (estimate - target) ** 2
                self.assertAlmostEqual(mass_total, 1)
                self.assertAlmostEqual(expectation, target)
                self.assertAlmostEqual(variance, sum(stochastic_score_variance(p, m, n, repeats)))

    def test_census_removes_task_sampling_not_attempt_noise(self):
        a, b = stochastic_score_variance([.5] * 89, [.5] * 89, 89)
        self.assertEqual(a, 0)
        self.assertAlmostEqual(b, .25 / 89)
        self.assertEqual(sum(stochastic_score_variance([0, 1], [0, 1], 2)), 0)

    def test_changed_subset_probability_by_enumeration(self):
        for N in range(1, 9):
            for k in range(N + 1):
                for n in range(N + 1):
                    samples = list(itertools.combinations(range(N), n))
                    observed = sum(not any(i < k for i in s) for s in samples) / len(samples)
                    self.assertAlmostEqual(observed, miss_all_changes(N, k, n))

    def test_completion_order_bias_is_exact(self):
        result = complete_cohort_example()
        self.assertEqual(result["equally_likely_subsets"], 20)
        self.assertAlmostEqual(result["complete_cohort_mean"], .5)
        self.assertAlmostEqual(result["first_two_completed_mean"], .275)

    def test_invalid_inputs(self):
        for args in (([], [], 1), ([.5], [.5, .5], 1), ([1.1], [.5], 1), ([.5], [.5], 0)):
            with self.assertRaises(ValueError):
                stochastic_score_variance(*args)


if __name__ == "__main__":
    unittest.main()
