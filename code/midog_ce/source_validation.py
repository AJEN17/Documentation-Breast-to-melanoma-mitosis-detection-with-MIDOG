"""Source holdout features, count-error targets and grouped Ridge validation."""
from dataclasses import replace

import numpy as np

from . import selector
from .point_metrics import aggregate, point_metrics
from .postprocess import select_centres
from .ranked_ap import point_ap


def support_panel(records, references, fit_ids):
    """Join only a verified export and a verified disjoint source role."""
    if set(records) != set(references) or set(records) & set(fit_ids):
        raise ValueError("HOLDOUT_BINDING_MISMATCH")
    panels, ranked, by_specimen = [], [], {}
    for name in sorted(records):
        record, ref = records[name], references[name]
        if (record["file"] != name or record["dimensions"] != ref["shape"]
                or record["spacing_um"] != ref["spacing"] or not ref["review_complete"]):
            raise ValueError("REFERENCE_GEOMETRY_OR_COVERAGE_MISMATCH")
        w, h = record["dimensions"]
        retained = select_centres(record["raw_predictions"], "harmonized")
        centres = [((a + c) / 2, (b + d) / 2) for a, b, c, d in ref["boxes"]]
        rows = selector.regional_features(name, w, h, record["spacing_um"], retained)
        target = selector.regional_targets(rows, w, h, centres, review_complete=True)
        panels.append((w, h, rows, target))
        candidates = [p[:2] for p in retained if p[2] > selector.OPERATING_CUTOFF]
        metrics = point_metrics(centres, candidates, record["spacing_um"])
        by_specimen[name] = {"scanner": ref["scanner"], "reference_mitoses": len(centres),
                             "full_grid_reference_mitoses": sum(
                                 x < (w // selector.TILE) * selector.TILE
                                 and y < (h // selector.TILE) * selector.TILE for x, y in centres),
                             "retained_candidates": len(retained),
                             "area_mm2": w * h * record["spacing_um"][0] * record["spacing_um"][1] / 1e6,
                             "candidate_score_quantiles": quantiles([p[2] for p in retained]),
                             "predicted_count": len(candidates), "operating": metrics,
                             "candidate_diagnostic": point_metrics(
                                 centres, [p[:2] for p in retained], record["spacing_um"]),
                             "nonzero_regions": int(np.count_nonzero(target)),
                             "error_units": int(target.sum())}
        ranked.append({"gt_xy": centres, "spacing_um": record["spacing_um"], "predictions": retained})
    operating = aggregate([item["operating"] for item in by_specimen.values()])
    area = sum(item["area_mm2"] for item in by_specimen.values())
    operating["FP_per_mm2"] = operating["FP"] / area
    scanners = {item["scanner"] for item in by_specimen.values()}
    scanner_counts = {scanner: sum(item["retained_candidates"] for item in by_specimen.values()
                                   if item["scanner"] == scanner) for scanner in sorted(scanners)}
    assessment = {"point_AP_7_5um": point_ap(ranked), "operating": operating, "area_mm2": area,
                  "candidate_diagnostic": aggregate([item["candidate_diagnostic"] for item in by_specimen.values()]),
                  "retained_candidates_per_scanner": scanner_counts, "specimens": by_specimen}
    return panels, assessment


def quantiles(values):
    return dict(zip(("min", "p05", "median", "p95", "max"),
                    map(float, np.quantile(values, [0, .05, .5, .95, 1])), strict=True)) if len(values) else None


def density_only(rows):
    return [replace(row, features=(row.features[0] / row.area_mm2,) +
                    (0.,) * (len(selector.FEATURES) - 1)) for row in rows]


def grouped_analysis(panels, fit_ids):
    rows = tuple(row for _, _, regions, _ in panels for row in regions)
    targets = np.concatenate([y for _, _, _, y in panels])
    by_group = {panel[2][0].specimen: panel for panel in panels}
    if len(by_group) != len(panels) or len(by_group) < 3:
        raise ValueError("INVALID_SPECIMEN_FOLDS")
    results, capture, coefficients, oof_truth, oof_scores = {}, [], [], [], []
    for group, (w, h, held_rows, y) in sorted(by_group.items()):
        train_rows = [row for row in rows if row.specimen != group]
        train_targets = np.concatenate([panel[3] for panel in panels if panel[2][0].specimen != group])
        model = selector.fit(train_rows, train_targets, generator_training_ids=set(fit_ids) | {group})
        density = selector.fit(density_only(train_rows), train_targets,
                               generator_training_ids=set(fit_ids) | {group})
        predicted = model.predict(held_rows)
        oof_truth.extend(y)
        oof_scores.extend(predicted)
        density_predicted = density.predict(density_only(held_rows))
        coefficients.append(model.coefficients)
        op_density = [row.features[0] / row.area_mm2 for row in held_rows]
        # V2.9G density is score mass. The older V2.3B comparator uses operating counts.
        predictions = (predicted, [row.features[2] for row in held_rows], op_density, y)
        indices = {row.origin: k for k, row in enumerate(held_rows)}
        captured = dict(zip(("ridge", "v29g_density", "operating_density", "source_oracle"),
                            (int(sum(y[indices[row.origin]] for row in selector.select(held_rows, rank, w, h)))
                             for rank in predictions), strict=True))
        capture.append(list(captured.values()))
        results[group] = {"training_specimens": sorted(set(by_group) - {group}), "regions": len(y),
                          "train_nonzero_regions": int(np.count_nonzero(train_targets)),
                          "nonzero_regions": int(np.count_nonzero(y)), "error_units": int(y.sum()),
                          "mae": float(np.abs(predicted - y).mean()), "zero_mae": float(y.mean()),
                          "density_mae": float(np.abs(density_predicted - y).mean()),
                          "constant_ranking": bool(np.ptp(predicted) == 0.),
                          "prediction_quantiles": quantiles(predicted), "capture": captured}
    fold_rows = list(results.values())
    lengths = [item["regions"] for item in fold_rows]
    summary = {key: {"pooled": float(np.average([item[key] for item in fold_rows], weights=lengths)),
                     "specimen_equal": float(np.mean([item[key] for item in fold_rows])),
                     "fold_range": quantiles([item[key] for item in fold_rows])}
               for key in ("mae", "zero_mae", "density_mae")}
    informative = [fold for fold in fold_rows if fold["error_units"]]
    total = sum(item["error_units"] for item in informative)
    wins = {label: sum(fold["capture"]["ridge"] > fold["capture"][label] for fold in informative)
            for label in ("v29g_density", "operating_density")}
    totals = dict(zip(("ridge", "v29g_density", "operating_density", "source_oracle"),
                      map(int, np.sum(capture, axis=0)), strict=True))
    error_sizes, frequencies = np.unique(targets.astype(int), return_counts=True)
    truth_ranks = selector._ranks(np.asarray(oof_truth))
    score_ranks = selector._ranks(np.asarray(oof_scores))
    correlation = float(np.corrcoef(truth_ranks, score_ranks)[0, 1]) if (
        np.ptp(truth_ranks) and np.ptp(score_ranks)) else None
    feasible = len(informative) >= 2 and bool(np.ptp(targets))
    useful = (feasible and summary["mae"]["specimen_equal"] < min(
        summary["zero_mae"]["specimen_equal"], summary["density_mae"]["specimen_equal"])
        and all(totals["ridge"] > totals[label] and 2 * count >= len(informative)
                for label, count in wins.items()))
    report = {"gate_B_distributed_signal": feasible, "gate_C_baseline_usefulness": useful,
              "n_specimen_groups": len(results), "patient_and_parent_slide_groups": None,
              "n_regions": len(targets), "n_nonzero_regions": int(np.count_nonzero(targets)),
              "fraction_zero": float(np.mean(targets == 0)),
              "error_histogram": dict(zip(map(str, error_sizes), map(int, frequencies), strict=True)),
              "total_error_units": total, "error_bearing_specimens": len(informative),
              "largest_specimen_share": max(item["error_units"] for item in fold_rows) / total if total else None,
              "folds": results, "mae": summary, "capture": totals, "specimen_capture_wins": wins,
              "pooled_descriptive_spearman": correlation,
              "coefficient_quantiles": {feature: quantiles(col) for feature, col in zip(
                  selector.FEATURES, np.asarray(coefficients).T, strict=True)}}
    return selector.fit(rows, targets, generator_training_ids=fit_ids), report
