from copy import deepcopy
import csv
from pathlib import Path
import unittest

import numpy as np

from demo import score_fixture, source_fixture
from midog_ce import acquisition, scoring, selector, source_comparison, source_validation
from midog_ce.point_metrics import point_metrics
from midog_ce.ranked_ap import point_ap, point_trace, resampled_ap


class SelectorTests(unittest.TestCase):
    def test_anisotropy_boundary_and_score_cutoff(self):
        rows = selector.regional_features("toy", 1025, 512, (0.25, 0.5), [
            (20, 20, .575), (23, 24, .7), (512, 20, .9), (1024, 25, .8),
        ])
        self.assertEqual([r.features[:2] for r in rows], [(1., 2.), (1., 1.)])
        self.assertAlmostEqual(rows[0].features[9], np.hypot(.75, 2.))
        self.assertAlmostEqual(rows[0].area_mm2, 512**2 * .25 * .5 / 1e6)
        target = selector.regional_targets(rows, 1025, 512, [(800, 40)], review_complete=True)
        np.testing.assert_array_equal(target, [1, 0])
        with self.assertRaises(ValueError):
            selector.regional_targets(rows, 1025, 512, [], review_complete=False)

    def test_grouped_source_and_challengers(self):
        records, references, fit_ids = source_fixture()
        panels, _ = source_validation.support_panel(records, references, fit_ids)
        ridge, report = source_validation.grouped_analysis(panels, fit_ids)
        self.assertEqual(report["n_specimen_groups"], 4)
        self.assertEqual(report["total_error_units"], 4)
        for name, fold in report["folds"].items():
            self.assertNotIn(name, fold["training_specimens"])
        captured = source_comparison.run(panels, fit_ids, historical=False)
        self.assertEqual(captured["ranking"]["oracle"]["units"], 4)
        self.assertEqual(captured["selected_cells"], 4)
        self.assertTrue({"logistic", "pairwise", "rank_fusion"} <= set(captured["ranking"]))
        width, height, cells, _ = panels[0]
        self.assertTrue((ridge.predict(cells) >= 0).all())
        self.assertEqual(selector.select(cells, np.zeros(len(cells)), width, height)[0].origin, (0, 0))
        with self.assertRaisesRegex(ValueError, "HOLDOUT_BINDING_MISMATCH"):
            source_validation.support_panel(records, references, {next(iter(records))})

    def test_controls_have_same_area_and_repeat(self):
        geometry = [{"filename": "toy", "id": 1, "width": 1536, "height": 1024, "spacing_um": [.25, .5]}]
        support = {"toy": [[600, 100, .66]]}
        arms = acquisition.acquisition(geometry, support, draw=42)
        self.assertEqual(arms, acquisition.acquisition(geometry, support, draw=42))
        self.assertEqual(arms["B"][0]["selected_area_mm2"], arms["C"][0]["selected_area_mm2"])
        self.assertEqual(arms["C"][0]["cells"][0]["bounds"], [512, 0, 1024, 512])


class ScoringTests(unittest.TestCase):
    def test_physical_radius_and_one_to_one_matching(self):
        truth = [(50, 50), (150, 150)]
        predicted = [(80, 50), (51, 50), (150, 166)]
        counts = point_metrics(truth, predicted, (0.25, 0.5))
        self.assertEqual((counts["TP"], counts["FP"], counts["FN"]), (1, 2, 1))

    def test_equal_score_ap_agrees_with_bootstrap_trace(self):
        item = {"gt_xy": [(10, 10)], "predictions": [(10, 10, .8), (90, 90, .8)], "spacing_um": (1, 1)}
        self.assertEqual(point_ap([item]), .5)
        self.assertEqual(resampled_ap([point_trace(item)], [0, 0], 2, True), .5)
        self.assertIsNone(point_ap([dict(item, gt_xy=[])]))

    def test_scoring_uses_strict_cutoff_and_common_draws(self):
        predictions, truth = score_fixture()
        out = scoring.evaluate(predictions, truth, draws=32)
        self.assertEqual(out, scoring.evaluate(predictions, truth, draws=32))
        z, ce = (out["models"][key] for key in ("Z", "CE42"))
        self.assertEqual((z["TP"], z["FP"], z["FN"], z["count_MAE"]), (2, 1, 1, 0))
        self.assertAlmostEqual(z["point_AP"], 5/6)
        self.assertEqual((ce["point_AP"], ce["F1"]), (1., 1.))
        self.assertEqual(out["advancement"]["status"], "PASS")
        incomplete = dict(predictions)
        del incomplete["CE43"]
        with self.assertRaisesRegex(ValueError, "CE_MODEL_PANEL"):
            scoring.evaluate(incomplete, truth, draws=32)
        altered = deepcopy(predictions)
        altered["A42"]["toy-A"]["spacing_um"] = [.5, .5]
        with self.assertRaisesRegex(ValueError, "CE_SCORE_GEOMETRY"):
            scoring.evaluate(altered, truth, draws=32)

    def test_public_advancement_gates_match_archived_csv(self):
        results = Path(__file__).resolve().parents[2] / "results"
        with (results / "ce-scores.csv").open(newline="", encoding="utf-8") as file:
            scores = {row["model"]: row for row in csv.DictReader(file)}
        with (results / "ce-gates.csv").open(newline="", encoding="utf-8") as file:
            gates = list(csv.DictReader(file))
        metrics = ("point_AP", "FP_per_mm2", "count_MAE", "recall")

        def compare(control, suffix):
            ce, baseline = scores[f"CE{suffix}"], scores[f"{control}{suffix}"]
            return {"delta_CE_minus_comparator": {m: float(ce[m]) - float(baseline[m]) for m in metrics}}

        by_seed = {str(s): {c: compare(c, str(s)) for c in scoring.CONTROLS} for s in scoring.SEEDS}
        mean = {c: compare(c, " mean") for c in scoring.CONTROLS}
        outcome = scoring.advancement(by_seed, mean)
        self.assertEqual(outcome["status"], "FAIL")
        actual = [g for g in gates if g["comparator"] in scoring.CONTROLS]
        self.assertEqual(len(actual), 27)
        for row in actual:
            control = outcome["against"][row["comparator"]]
            criterion, seed = row["criterion"], row["seed_or_mean"]
            gate = control[criterion] if seed == "mean" else control["by_seed"][seed][criterion]
            self.assertEqual(gate["status"], row["status"])
            self.assertAlmostEqual(gate["value"], float(row["observed"]))
            self.assertAlmostEqual(gate["limit"], float(row["bound"]))


if __name__ == "__main__":
    unittest.main()
