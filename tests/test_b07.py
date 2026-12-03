from itertools import combinations, product
import json
from pathlib import Path
from statistics import mean, pvariance
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from research import b07


class BundleStatisticsTests(unittest.TestCase):
    def test_all_k_match_direct_enumeration(self):
        panel = (
            ((1, 1, 1, 0), (1, 1, 1, 0)),
            ((0, 1, 1, 1), (1, 0, 1, 1)),
            ((1, 1, 1, 1), (1, 0, 1, 0)),
            ((0, 0, 1, 0), (1, 1, 1, 1)),
        )
        tasks = [b07.task_counts(*task) for task in panel]
        for size in range(1, 5):
            indices = list(combinations(range(4), size))
            sides = [
                [[int(all(runs[index] for index in subset)) for subset in indices] for runs in pair]
                for pair in panel
            ]
            unpaired = [a - b for first, second in product(sides, repeat=2) for a, b in product(first[0], second[1])]
            paired_task = [a - b for left, right in sides for a, b in product(left, right)]
            aligned = [a - b for left, right in sides for a, b in zip(left, right)]
            stats = b07.bundle_statistics(tasks, size)
            for design, differences in zip(b07.DESIGNS, (unpaired, paired_task, aligned)):
                self.assertAlmostEqual(stats[f"variance_{design}"], pvariance(differences))
                self.assertAlmostEqual(stats["mean_difference_all_designs"], mean(differences))
            if size <= 2:
                disjoint = [
                    a - b
                    for left, right in sides
                    for first, a in zip(indices, left)
                    for second, b in zip(indices, right)
                    if set(first).isdisjoint(second)
                ]
                self.assertAlmostEqual(stats["shared_task_disjoint_indices"]["variance"], pvariance(disjoint))
            else:
                self.assertNotIn("shared_task_disjoint_indices", stats)
        self.assertEqual(stats["covariance_seed"], 0)

    def test_k3_failure_keys_and_oracle(self):
        first, second = (0, 1, 1, 1), (1, 0, 1, 1)
        same = b07.task_counts(first, first)
        different = b07.task_counts(first, second)
        self.assertEqual(b07.bundle_statistics([same], 3)["covariance_seed"], 3 / 16)
        self.assertEqual(b07.bundle_statistics([different], 3)["covariance_seed"], -1 / 16)
        combined = b07.bundle_statistics([same, different], 3)
        self.assertEqual(combined["covariance_seed"], 1 / 16)
        self.assertEqual(combined["gain_seed_over_task"], 1 / 3)
        self.assertEqual(combined["oracle_gain"], 1)

    def test_degenerate_variance_and_seed_independent_panel(self):
        failed, passed, three = (0,) * 4, (1,) * 4, (1, 1, 1, 0)
        tasks = [b07.task_counts(failed, failed), b07.task_counts(passed, passed)]
        degenerate = b07.bundle_statistics(tasks, 3)
        self.assertEqual(degenerate["variance_unpaired"], 0.5)
        self.assertIsNone(degenerate["gain_seed_over_task"])
        self.assertIsNone(degenerate["oracle_gain"])
        self.assertEqual(degenerate["variance_reduction_seed_vs_task"], 0)
        nondegenerate = b07.bundle_statistics([b07.task_counts(three, passed)], 3)
        self.assertEqual(nondegenerate["covariance_seed"], 0)
        self.assertTrue(nondegenerate["oracle_below_target_on_panel"])

    def test_task_cluster_bootstrap_is_deterministic(self):
        failed, three = (0,) * 4, (1, 1, 1, 0)
        tasks = [b07.task_counts(failed, failed), b07.task_counts(three, three)]
        uncertainty = b07.bootstrap(tasks, repetitions=128)
        self.assertEqual(uncertainty, b07.bootstrap(tasks, repetitions=128))
        primary = uncertainty["by_k"][3]
        self.assertGreater(primary["undefined_seed_gain_share"], 0.05)
        self.assertEqual(primary["defined_seed_gain_draws"] + 128 * primary["undefined_seed_gain_share"], 128)
        assessment = b07.assess_primary(b07.bundle_statistics(tasks, 3), uncertainty)
        self.assertEqual(assessment["outcome"], "evidence_insufficient")


class StageTests(unittest.TestCase):
    def test_official_reward_tolerance(self):
        self.assertTrue(b07.official_success(1 - 1e-6))
        self.assertTrue(b07.official_success(1 + 1e-6))
        self.assertFalse(b07.official_success(1 - 2e-6))
        self.assertFalse(b07.official_success(1 + 2e-6))
        for invalid in (None, True, "1", float("nan"), float("inf")):
            self.assertFalse(b07.finite_json_number(invalid))

    def test_development_audit_does_not_inspect_holdout_outcomes(self):
        ids = [f"synthetic-{index}" for index in range(114)]
        dev, holdout = b07.split_tasks(ids)
        self.assertEqual((len(dev), len(holdout), len(set(dev + holdout))), (38, 76, 114))
        self.assertEqual(b07.split_tasks(reversed(ids)), (dev, holdout))
        panel = []
        for _ in range(2):
            panel.append({
                task_id: {
                    (trial, trial + 100): {
                        "termination_reason": "agent_stop",
                        "reward_info": {"reward": 1},
                    }
                    for trial in range(4)
                }
                for task_id in ids
            })
        panel[0][holdout[0]][(0, 100)] = {"termination_reason": "infrastructure_error"}
        with TemporaryDirectory() as tmpdir, patch.object(
            b07, "load_pinned_panel", return_value=(*panel, {"synthetic": True})
        ), patch.object(b07, "score_tasks", side_effect=AssertionError("Scoring must stay blocked")):
            path = Path(tmpdir) / "development.json"
            dev_report = b07.evaluate("development", None, None)
            self.assertEqual(dev_report["status"], "development_audit_passed")
            self.assertEqual(dev_report["task_ids"], dev)
            path.write_text(json.dumps(dev_report), encoding="utf-8")
            report = b07.evaluate("holdout", None, None, path)
            self.assertEqual(report["status"], "blocked_input_review")
            self.assertEqual(report["task_ids"], holdout)
            model_audit = report["audit"][b07.MODELS[0]]
            self.assertEqual(model_audit["issues"], {"infrastructure_error": 1, "missing_or_invalid_reward": 1})
            self.assertNotIn("by_k", report)


if __name__ == "__main__":
    unittest.main()
