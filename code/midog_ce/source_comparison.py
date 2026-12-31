"""Prespecified breast-source ranking comparison. No file access or detector fits."""

from collections import Counter

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit

from . import selector
from .source_validation import density_only

PENALTY = 0.10
RANDOM_DRAWS, RANDOM_SEED = 1000, 20261230
BOOTSTRAP_DRAWS, BOOTSTRAP_SEED = 10000, 20261231
HISTORICAL_COUNTS = {"ridge": 110, "score_mass": 96, "operating_density": 68, "oracle": 169}
CHALLENGERS = ("logistic", "pairwise", "rank_fusion")


def logistic_loss(parameters, design, outcome, weights, penalty):
    logits = np.einsum('ij,j->i', design, parameters)
    values = np.logaddexp(0.0, logits) - outcome * logits
    loss = np.sum(weights * values) + 0.5 * np.sum(penalty * parameters ** 2)
    gradient = np.einsum('ij,i->j', design, weights * (expit(logits) - outcome)) + penalty * parameters
    return float(loss), gradient


def fit_logistic(design, outcome, weights, penalty):
    result = minimize(
        logistic_loss, np.zeros(design.shape[1]),
        args=(design, outcome, weights, penalty), method="L-BFGS-B", jac=True,
        options={"maxiter": 500, "ftol": 1e-14, "gtol": 1e-9},
    )
    loss, gradient = logistic_loss(result.x, design, outcome, weights, penalty)
    if not result.success or not np.isfinite(loss) or np.max(np.abs(gradient)) > 2e-6:
        raise ValueError("FROZEN_OPTIMIZER_DID_NOT_CONVERGE")
    return result.x


def pair_design(standard, targets, groups):
    blocks, weights = [], []
    for group in np.unique(groups):
        x, y = standard[groups == group], targets[groups == group]
        high, low = np.nonzero(y[:, None] > y[None, :])
        if high.size:
            gains = y[high] - y[low]
            blocks.append(x[high] - x[low])
            weights.append(gains / gains.sum())
    if not blocks:
        raise ValueError("NO_INFORMATIVE_SOURCE_PAIRS")
    return np.concatenate(blocks), np.concatenate(weights) / len(blocks), len(blocks)


def fuse(*scores):
    return sum(1.0 / (61.0 + selector._ranks(-np.asarray(column))) for column in scores)


def selected_indices(row, scores):
    _, width, height, regions, _ = row
    index = {region.origin: i for i, region in enumerate(regions)}
    return np.array([index[item.origin] for item in selector.select(regions, scores, width, height)], dtype=int)


def fit_baselines(train, held, generator_ids):
    group, _, _, test_regions, y = held
    rows = [region for _, _, _, regions, _ in train for region in regions]
    targets = np.concatenate([truth for _, _, _, _, truth in train])
    blocked_ids = set(generator_ids) | {group}
    model = selector.fit(rows, targets, generator_training_ids=blocked_ids)
    density = selector.fit(density_only(rows), targets, generator_training_ids=blocked_ids)
    ridge = model.predict(test_regions)
    density_pred = density.predict(density_only(test_regions))
    scores = {
        "ridge": ridge,
        "score_mass": [row.features[2] for row in test_regions],
        "operating_density": [row.features[0] / row.area_mm2 for row in test_regions],
        "oracle": y,
    }
    baseline_mae = {
        "ridge": np.abs(ridge - y).mean(),
        "zero": y.mean(),
        "density_ridge": np.abs(density_pred - y).mean(),
    }
    return model, scores, baseline_mae


def challenger_scores(train, held, ridge, baseline):
    rows = [region for _, _, _, regions, _ in train for region in regions]
    groups = np.array([row.specimen for row in rows])
    _, index, sizes = np.unique(groups, return_inverse=True, return_counts=True)
    weights = 1.0 / (len(sizes) * sizes[index])
    truth = np.concatenate([y for _, _, _, _, y in train])
    labels = (truth > 0).astype(float)
    if labels.min() == labels.max():
        raise ValueError("SOURCE_FOLD_LACKS_BOTH_CLASSES")
    standard = (np.array([row.features for row in rows]) - ridge.mean) / ridge.scale
    test = (np.array([row.features for row in held[3]]) - ridge.mean) / ridge.scale
    penalty = np.full(test.shape[1], PENALTY)
    beta = fit_logistic(
        np.column_stack((np.ones(len(rows)), standard)), labels, weights, np.r_[0.0, penalty]
    )
    pairs, pair_weights, pair_groups = pair_design(standard, truth, groups)
    pair_beta = fit_logistic(pairs, np.ones(len(pairs)), pair_weights, penalty)
    logit = beta[0] + np.einsum('ij,j->i', test, beta[1:])
    severity = np.sum(weights * truth) / np.sum(weights * labels)
    return {
        "logistic": logit,
        "pairwise": np.einsum('ij,j->i', test, pair_beta),
        "rank_fusion": fuse(baseline["ridge"], baseline["score_mass"], baseline["operating_density"]),
        "ridge_unclipped_diagnostic": np.einsum("ij,j->i", test, ridge.coefficients) + ridge.intercept,
    }, {"training_pair_count": len(pairs), "training_pair_groups": pair_groups,
        "logistic_expected_count_mae": float(np.abs(severity * expit(logit) - held[4]).mean())}


def counts(indices, truth):
    chosen = truth[indices]
    return {"units": int(chosen.sum()), "error_cells": int(np.count_nonzero(chosen))}


def pct_interval(values):
    return [float(x) for x in np.quantile(values, [0.025, 0.975])]


def paired_difference(candidate, ridge, errors, draws):
    delta = np.asarray(candidate, dtype=int) - ridge
    informative = delta[errors > 0]
    bootstrap_gain, bootstrap_total = delta[draws].sum(axis=1), errors[draws].sum(axis=1)
    valid = bootstrap_total > 0
    if not valid.any():
        raise ValueError("NO_VALID_CLUSTER_BOOTSTRAP")
    return {
        "gain_units": int(delta.sum()),
        "gain_pp": float(100 * delta.sum() / errors.sum()),
        "unit_gain_interval_95": pct_interval(bootstrap_gain),
        "pp_gain_interval_95": pct_interval(100 * bootstrap_gain[valid] / bootstrap_total[valid]),
        "valid_ratio_draws": int(valid.sum()),
        "wins_ties_losses_errors_only": [int(np.count_nonzero(f(informative, 0)))
                                         for f in (np.greater, np.equal, np.less)],
        "worst_leave_one_specimen_out_gain_units": int(delta.sum() - delta.max()),
    }


def run(panels, generator_ids, *, historical):
    panel = sorted([(rows[0].specimen, w, h, rows, y) for w, h, rows, y in panels],
                   key=lambda item: item[0])
    groups = [row[0] for row in panel]
    if len(set(groups)) != len(groups) or set(groups) & set(generator_ids):
        raise ValueError("SOURCE_GROUP_LEAKAGE")
    if any(set(region.specimen for region in row[3]) != {row[0]} for row in panel):
        raise ValueError("MIXED_SOURCE_GROUP")
    histogram = Counter(int(y) for row in panel for y in row[4])
    quotas = [len(selected_indices(row, row[4])) for row in panel]
    if historical and (len(panel), histogram, sum(quotas)) != (
        18, Counter({0: 2100, 1: 163, 2: 4, 3: 1}), 484
    ):
        raise ValueError("HISTORICAL_PANEL_OR_BUDGET_MISMATCH")
    folds, frozen, totals = [], [], Counter()
    for index, held in enumerate(panel):
        train = panel[:index] + panel[index + 1:]
        model, baseline, mae = fit_baselines(train, held, generator_ids)
        measures = {key: counts(selected_indices(held, scores), held[4])
                    for key, scores in baseline.items()}
        totals.update({key: value["units"] for key, value in measures.items()})
        folds.append({"specimen": held[0], "eligible": len(held[4]), "quota": quotas[index],
                      "review_area_mm2": quotas[index] * held[3][0].area_mm2,
                      "error_units": int(held[4].sum()),
                      "error_cells": int(np.count_nonzero(held[4])),
                      "mae": mae, "capture": measures})
        frozen.append((train, held, model, baseline))
    mae_summary = {k: float(np.mean([fold["mae"][k] for fold in folds]))
                   for k in ("ridge", "zero", "density_ridge")}
    errors = np.array([fold["error_units"] for fold in folds], dtype=int)
    if historical and (dict(totals) != HISTORICAL_COUNTS or np.count_nonzero(errors) != 16
                       or [round(mae_summary[k], 6) for k in ("ridge", "zero", "density_ridge")]
                       != [0.128271, 0.081117, 0.142556]):
        raise ValueError("FROZEN_REPLAY_MISMATCH")
    for fold, (train, held, model, baseline) in zip(folds, frozen, strict=True):
        scores, diagnostics = challenger_scores(train, held, model, baseline)
        fold["diagnostics"] = diagnostics
        frozen_selection = selected_indices(held, baseline["ridge"])
        for key, values in scores.items():
            chosen = selected_indices(held, values)
            fold["capture"][key] = counts(chosen, held[4])
            fold["capture"][key]["shared_cells_with_ridge"] = int(np.intersect1d(chosen, frozen_selection).size)
    rng = np.random.Generator(np.random.PCG64(RANDOM_SEED))
    random_counts = np.zeros((len(panel), RANDOM_DRAWS, 2), dtype=int)
    for index, (_, _, _, _, truth) in enumerate(panel):
        for draw in range(RANDOM_DRAWS):
            chosen = truth[rng.choice(len(truth), size=quotas[index], replace=False)]
            random_counts[index, draw] = (chosen.sum(), np.count_nonzero(chosen))
        folds[index]["random_mean_units"] = float(random_counts[index, :, 0].mean())
    random_total = random_counts.sum(axis=0)
    random_expected = sum(k / len(row[4]) * row[4].sum() for k, row in zip(quotas, panel, strict=True))
    ranking = {}
    for policy in folds[0]["capture"]:
        entries = [fold["capture"][policy] for fold in folds]
        units, cells = [sum(row[key] for row in entries) for key in ("units", "error_cells")]
        ranking[policy] = {"units": units, "percent_captured": 100.0 * units / errors.sum(),
                           "precision_at_budget": cells / sum(quotas),
                           "recall_at_budget": cells / sum(fold["error_cells"] for fold in folds)}
    bootstrap = np.random.Generator(np.random.PCG64(BOOTSTRAP_SEED))
    draws = bootstrap.integers(0, len(panel), size=(BOOTSTRAP_DRAWS, len(panel)))
    ridge_units = np.array([fold["capture"]["ridge"]["units"] for fold in folds])
    contrasts = {name: paired_difference([fold["capture"][name]["units"] for fold in folds],
                                         ridge_units, errors, draws) for name in CHALLENGERS}
    primary = contrasts["logistic"]
    screen = {
        "gain_at_least_nine": primary["gain_units"] >= 9,
        "strict_wins_at_least_half": 2 * primary["wins_ties_losses_errors_only"][0] >= np.count_nonzero(errors),
        "beats_both_density_baselines": all(ranking["logistic"]["units"] > totals[name]
                                           for name in ("score_mass", "operating_density")),
        "remains_positive_without_any_one_specimen": primary["worst_leave_one_specimen_out_gain_units"] > 0,
        "interval_excludes_zero": primary["unit_gain_interval_95"][0] > 0,
    }
    return {
        "kind": "source_ranking_comparison_v1", "original_gate_B": "PASS" if historical else None,
        "original_gate_C": "FAIL" if historical else None,
        "specimens": len(panel), "eligible_cells": sum(histogram.values()), "selected_cells": sum(quotas),
        "review_area_mm2": sum(row["review_area_mm2"] for row in folds),
        "error_histogram": dict(sorted(histogram.items())), "error_units": int(errors.sum()),
        "folds": folds, "frozen_specimen_equal_mae": mae_summary,
        "ranking": ranking, "paired_vs_ridge": contrasts,
        "random": {"mean_units": float(random_total[:, 0].mean()),
                   "expected_units_exact": float(random_expected), "units_95": pct_interval(random_total[:, 0]),
                   "mean_percent_captured": float(100 * random_total[:, 0].mean() / errors.sum()),
                   "precision_at_budget": float(random_total[:, 1].mean() / sum(quotas)),
                   "recall_at_budget": float(random_total[:, 1].mean() / sum(f["error_cells"] for f in folds))},
        "logistic_screen": {k: bool(v) for k, v in screen.items()},
        "independent_validation": False, "melanoma_deployment": "NOT_AUTHORIZED",
    }
