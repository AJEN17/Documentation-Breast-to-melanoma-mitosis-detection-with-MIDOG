"""Final CE scoring and safeguards for a caller-supplied nine-model panel."""

import math

import numpy as np

from ._checks import require
from .point_metrics import aggregate, point_metrics
from .postprocess import select_centres
from .ranked_ap import point_ap, point_trace, resampled_ap


BOOTSTRAP_SEED = 20261127


def score_cases(records, truth, cutoff):
    ranked = [{"gt_xy":truth[name],"spacing_um":record["spacing_um"],
               "predictions":select_centres(record["raw_predictions"],"harmonized")}
              for name in sorted(records) for record in (records[name],)]
    def matches(threshold):
        return [point_metrics(x["gt_xy"],[p[:2] for p in x["predictions"] if p[2]>threshold],x["spacing_um"])
                for x in ranked]
    op = matches(cutoff)
    low = matches(.05)
    area = sum(math.prod(r["spacing_um"])*math.prod(r.get("dimensions") or (r["width"],r["height"]))/1e6
               for r in records.values())
    return ({
        "operating_threshold":cutoff,"point_AP_7_5um":point_ap(ranked),
        "operating":aggregate(op),"diagnostic_gt_0_05":aggregate(low),"area_mm2":area,
        "candidate_density_mm2":sum(x["predicted"] for x in low)/area,
        "unmatched_density_mm2":sum(x["FP"] for x in low)/area,
        "per_specimen":dict(zip(sorted(records),op,strict=True)),
    },ranked)


SEEDS = (42, 43)
CONTROLS = ("A", "B", "C")
CUTOFF = .575
DRAWS = 2000
LIMITS = {"mean_AP_gain_minimum": {"A": .020, "B": .030, "C": .030},
          "AP_gain_each_seed_strictly_above": 0.,
          "FP_per_mm2_increase_maximum": 1., "count_MAE_increase_maximum": .50,
          "recall_decrease_maximum": .03}
OPERATING = {
    "precision": "pooled_precision", "recall": "pooled_recall", "F1": "pooled_F1",
    "TP": "TP", "FP": "FP", "FN": "FN", "count_MAE": "count_MAE", "signed_count_bias": "count_bias",
}
CASE = {"precision": "precision", "recall": "recall", "F1": "F1", "TP": "TP", "FP": "FP", "FN": "FN",
        "count_MAE": "absolute_count_error", "signed_count_bias": "count_bias"}
DIRECTION = {"point_AP": 1, "precision": 1, "recall": 1, "F1": 1, "TP": 1,
             "FP": -1, "FN": -1, "count_MAE": -1, "FP_per_mm2": -1,
             "absolute_signed_bias": -1}


def model_summary(records, truth):
    summary, ranked = score_cases(records, truth, CUTOFF)
    results = {name: summary["operating"][key] for name, key in OPERATING.items()}
    results["point_AP"] = summary["point_AP_7_5um"]
    results["FP_per_mm2"] = results["FP"] / summary["area_mm2"]
    return results, summary, ranked


def json_interval(values):
    finite = values[np.isfinite(values)]
    bounds = np.quantile(finite, [.025, .975]).tolist() if finite.size else None
    return {"percentile_95": bounds, "undefined_draws": int(values.size - finite.size)}


def resampled_metrics(summary, ranked, names, indices, gt_counts, areas):
    traces = [point_trace(case) for case in ranked]
    ap = summary["point_AP_7_5um"]
    if ap is not None:
        require(math.isclose(resampled_ap(traces, range(len(names)), int(gt_counts.sum()), True),
                             ap, rel_tol=0, abs_tol=1e-12), "CE_POINT_TRACE_PARITY")
    aps = np.array([resampled_ap(traces, draw, int(gt_counts[draw].sum()), True) for draw in indices])

    def totals(key):
        return np.array([summary["per_specimen"][n][key] for n in names])[indices].sum(axis=1)

    tp, fp, fn = (totals(key) for key in ("TP", "FP", "FN"))
    with np.errstate(divide="ignore", invalid="ignore"):
        return {"point_AP": aps, "TP": tp, "FP": fp, "FN": fn,
                "F1": 2*tp/(2*tp+fp+fn), "precision": tp/(tp+fp), "recall": tp/(tp+fn),
                "FP_per_mm2": fp/areas[indices].sum(axis=1),
                "count_MAE": totals("absolute_count_error")/len(names),
                "signed_count_bias": totals("count_bias")/len(names)}


def per_case_values(summary, ranked, names, areas):
    return [{key: row[origin] for key, origin in CASE.items()} |
            {"point_AP": point_ap([case]), "FP_per_mm2": row["FP"]/float(area),
             "absolute_signed_bias": abs(row["count_bias"])}
            for name, case, area in zip(names, ranked, areas, strict=True)
            for row in (summary["per_specimen"][name],)]


def difference(after, before):
    return {k: after[k] - v if after[k] is not None and v is not None else None for k, v in before.items()}


def mean_metrics(first, second):
    return {k: (v + second[k])/2 if v is not None and second[k] is not None else None
            for k, v in first.items()}


def consistency(after, before):
    contrast = [difference(a, b) for a, b in zip(after, before, strict=True)]
    result = {}
    for k, direction in DIRECTION.items():
        values = [item[k] * direction for item in contrast if item[k] is not None]
        result[k] = {"CE_better": sum(x > 0 for x in values), "tie": sum(x == 0 for x in values),
                     "CE_worse": sum(x < 0 for x in values), "undefined": len(contrast) - len(values)}
    return result


def comparison(after, before, sampled_after, sampled_before, cases_after, cases_before):
    delta = difference(after, before)
    return {"delta_CE_minus_comparator": delta,
            "relative_change_pct": {k: 100*v/before[k] if v is not None and before[k] not in (0, None) else None
                                    for k, v in delta.items() if k != "signed_count_bias"},
            "paired_ROI_bootstrap": {k: json_interval(v) for k, v in difference(sampled_after, sampled_before).items()},
            "specimen_consistency": consistency(cases_after, cases_before)}


def test_gate(observed, bound, criterion):
    passed = observed is not None and criterion(observed, bound)
    return {"value": observed, "limit": bound, "status": "PASS" if passed else "FAIL",
            "defined": observed is not None}


def advancement(by_seed, paired_means):
    comparisons = {}
    for control in CONTROLS:
        per_seed = {}
        for seed in SEEDS:
            delta = by_seed[str(seed)][control]["delta_CE_minus_comparator"]
            per_seed[str(seed)] = {
                "AP_strictly_positive": test_gate(delta["point_AP"], 0., lambda x, b: x > b),
                "FP_per_mm2_increase": test_gate(delta["FP_per_mm2"], LIMITS["FP_per_mm2_increase_maximum"],
                                                lambda x, b: x <= b),
                "count_MAE_increase": test_gate(delta["count_MAE"], LIMITS["count_MAE_increase_maximum"],
                                               lambda x, b: x <= b),
                "recall_change": test_gate(delta["recall"], -LIMITS["recall_decrease_maximum"],
                                           lambda x, b: x >= b),
            }
        avg = test_gate(paired_means[control]["delta_CE_minus_comparator"]["point_AP"],
                        LIMITS["mean_AP_gain_minimum"][control], lambda x, b: x >= b)
        passed = avg["status"] == "PASS" and all(
            gate["status"] == "PASS" for checks in per_seed.values() for gate in checks.values())
        comparisons[control] = {"mean_AP_gain": avg, "by_seed": per_seed, "status": "PASS" if passed else "FAIL"}
    return {"limits": LIMITS, "against": comparisons,
            "status": "PASS" if all(x["status"] == "PASS" for x in comparisons.values()) else "FAIL"}


def evaluate(predictions, truth, draws=DRAWS, *, cohort="supplied specimen panel"):
    expected = {"Z"} | {f"{policy}{seed}" for policy in (*CONTROLS, "CE") for seed in SEEDS}
    require(set(predictions) == expected, "CE_MODEL_PANEL")
    require(isinstance(draws, int) and draws > 0, "CE_BOOTSTRAP_DRAWS")
    names = sorted(truth)
    require(names and all(set(records) == set(names) for records in predictions.values()), "CE_SCORE_ROSTER")
    require(all(records[name][key] == predictions["Z"][name][key]
                for records in predictions.values() for name in names
                for key in ("dimensions", "spacing_um")), "CE_SCORE_GEOMETRY")
    gt_counts = np.array([len(truth[n]) for n in names])
    areas = np.array([math.prod(predictions["Z"][name]["dimensions"]) *
                      math.prod(predictions["Z"][name]["spacing_um"])/1e6 for name in names])
    indices = np.random.Generator(np.random.PCG64(BOOTSTRAP_SEED)).integers(len(names),
                                                                         size=(draws, len(names)))
    values, sampled, cases = {}, {}, {}
    for arm, records in predictions.items():
        values[arm], summary, ranked = model_summary(records, truth)
        sampled[arm] = resampled_metrics(summary, ranked, names, indices, gt_counts, areas)
        cases[arm] = per_case_values(summary, ranked, names, areas)
    policies = (*CONTROLS, "CE")
    means = {policy: mean_metrics(*(values[f"{policy}{seed}"] for seed in SEEDS)) for policy in policies}
    means["Z"] = values["Z"]
    average_draws = {policy: mean_metrics(*(sampled[f"{policy}{seed}"] for seed in SEEDS)) for policy in policies}
    average_draws["Z"] = sampled["Z"]
    average_cases = {policy: [mean_metrics(a, b) for a, b in zip(cases[f"{policy}42"],
                                                               cases[f"{policy}43"], strict=True)]
                     for policy in policies}
    average_cases["Z"] = cases["Z"]
    per_seed = {}
    for seed in SEEDS:
        ce = f"CE{seed}"
        per_seed[str(seed)] = {}
        for control in ("Z", *CONTROLS):
            compare_to = control if control == "Z" else f"{control}{seed}"
            per_seed[str(seed)][control] = comparison(values[ce], values[compare_to], sampled[ce],
                                                     sampled[compare_to], cases[ce], cases[compare_to])
    both = {control: comparison(means["CE"], means[control], average_draws["CE"], average_draws[control],
                                average_cases["CE"], average_cases[control])
            for control in ("Z", *CONTROLS)}
    return {"cohort": cohort, "specimens": len(names), "training_seeds": list(SEEDS),
            "matching_radius_um": 7.5, "operating_cutoff_strict_gt": CUTOFF,
            "models": values, "model_two_seed_arithmetic_means": means,
            "CE_contrasts_by_seed": per_seed, "CE_two_seed_mean_contrasts": both,
            "bootstrap": {"unit": "paired E specimen", "seed": BOOTSTRAP_SEED, "draws": draws,
                          "common_draws_across_models_and_seeds": True},
            "advancement": advancement(per_seed, both),
            "outputs_case_level_records": False}
