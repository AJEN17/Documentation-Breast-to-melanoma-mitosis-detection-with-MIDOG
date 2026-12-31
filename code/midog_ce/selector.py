"""Pure count-error selector. File custody and detector inference are caller responsibilities."""

from dataclasses import dataclass
import math

import numpy as np


TILE = 512
OPERATING_CUTOFF = 0.575
RIDGE_PENALTY = 10.0


@dataclass(frozen=True)
class Region:
    specimen: str
    origin: tuple[int, int]
    area_mm2: float
    features: tuple[float, ...]


@dataclass(frozen=True)
class Ridge:
    mean: tuple[float, ...]
    scale: tuple[float, ...]
    coefficients: tuple[float, ...]
    intercept: float

    def predict(self, regions):
        values = np.asarray([region.features for region in regions])
        if values.ndim != 2 or values.shape[1] != len(FEATURES) or not np.isfinite(values).all():
            raise ValueError("Invalid prediction features")
        standardized = (values - self.mean) / self.scale
        return np.maximum(0, np.einsum("ij,j->i", standardized, self.coefficients) + self.intercept)


FEATURES = ("operating_count", "retained_count", "score_mass_mm2", "mean_score",
            "max_score", "score_std", "lower_quartile", "upper_quartile",
            "near_cutoff_count", "mean_nearest_distance_um", "area_mm2")


def grid(width, height):
    if type(width) is not int or type(height) is not int or min(width, height) < TILE:
        raise ValueError("Invalid native ROI size")
    return [(x, y) for x in range(0, width - TILE + 1, TILE)
            for y in range(0, height - TILE + 1, TILE)]


def _points(values, width, height):
    for point in values:
        x, y, *rest = point
        if not (0 <= x < width and 0 <= y < height):
            raise ValueError("Point outside native ROI")
        yield (int(x // TILE) * TILE, int(y // TILE) * TILE), x, y, rest


def regional_features(specimen, width, height, spacing_um, retained):
    """Consume already suppressed native [x, y, score, …] rows in committed order."""
    sx, sy = spacing_um
    if not all(math.isfinite(size) and size > 0 for size in (sx, sy)):
        raise ValueError("Invalid physical spacing")
    area = TILE ** 2 * sx * sy / 1e6
    buckets = {origin: [] for origin in grid(width, height)}
    for origin, x, y, (score, *_) in _points(retained, width, height):
        if not 0.05 < score <= 1:
            raise ValueError("Candidate outside the frozen retained score range")
        if origin in buckets:
            buckets[origin].append((x, y, score))
    output = []
    for origin, bucket in buckets.items():
        count = len(bucket)
        scores = np.asarray([row[2] for row in bucket])
        nearest = 0.0
        if count > 1:
            xy = np.asarray([(x * sx, y * sy) for x, y, _ in bucket])
            squared = np.sum((xy[:, None] - xy[None, :]) ** 2, axis=2)
            np.fill_diagonal(squared, np.inf)
            nearest = float(np.sqrt(squared.min(axis=1)).mean())
        features = (int(np.count_nonzero(scores > OPERATING_CUTOFF)), count,
                    sum(scores) / area, scores.mean() if count else 0.,
                    scores.max() if count else 0., scores.std() if count else 0.,
                    np.quantile(scores, .25) if count else 0., np.quantile(scores, .75) if count else 0.,
                    int(np.count_nonzero((scores >= .525) & (scores <= .625))), nearest, area)
        output.append(Region(specimen, origin, area, tuple(map(float, features))))
    return output


def regional_targets(regions, width, height, centres, *, review_complete):
    """Compile net absolute count error only from authorized complete breast ROIs."""
    counts = dict.fromkeys(grid(width, height), 0)
    if review_complete is not True or list(counts) != [row.origin for row in regions] or not regions:
        raise ValueError("Supervision requires the complete reviewed ROI grid")
    if len({region.specimen for region in regions}) != 1:
        raise ValueError("Regional targets must belong to one specimen")
    for origin, _, _, extra in _points(centres, width, height):
        if extra:
            raise ValueError("Expected authorized category-1 centre coordinates")
        if origin in counts:
            counts[origin] += 1
    return np.asarray([abs(row.features[0] - counts[row.origin]) for row in regions])


def fit(regions, targets, *, generator_training_ids):
    values = np.asarray([row.features for row in regions])
    targets = np.asarray(targets, dtype=np.float64)
    specimens = [region.specimen for region in regions]
    training_ids = set(generator_training_ids)
    if not training_ids or set(specimens) & training_ids:
        raise ValueError("Detector fit specimen leaked into predictor supervision")
    if (len(set(specimens)) < 2 or values.shape != (len(targets), len(FEATURES))
            or targets.shape != (len(regions),) or not np.isfinite(values).all()
            or not np.isfinite(targets).all() or (targets < 0).any()
            or len({(row.specimen, row.origin) for row in regions}) != len(regions)):
        raise ValueError("Invalid predictor training panel")
    _, index, counts = np.unique(specimens, return_inverse=True, return_counts=True)
    weights = 1. / counts[index]  # Each specimen contributes unit total weight.
    mean = np.average(values, axis=0, weights=weights)
    scale = np.sqrt(np.average((values - mean) ** 2, axis=0, weights=weights))
    scale[scale == 0.] = 1.
    standard = (values - mean) / scale
    intercept = np.average(targets, weights=weights)
    gram = np.einsum("ij,i,ik->jk", standard, weights, standard)
    rhs = np.einsum("ij,i,i->j", standard, weights, targets - intercept)
    coefficients = np.linalg.solve(gram + np.eye(len(FEATURES)) * RIDGE_PENALTY, rhs)
    if not np.isfinite(coefficients).all():
        raise ValueError("Nonfinite fitted coefficients")
    return Ridge(tuple(mean), tuple(scale), tuple(coefficients), float(intercept))


def validate_by_specimen(regions, targets, *, generator_training_ids):
    """One held-out validation prediction per region; no parameter selection."""
    targets = np.asarray(targets)
    groups = np.asarray([row.specimen for row in regions])
    predictions = np.empty(len(regions))
    for group in np.unique(groups):
        mask = groups != group
        model = fit([regions[i] for i in np.flatnonzero(mask)], targets[mask],
                    generator_training_ids=set(generator_training_ids) | {group})
        predictions[~mask] = model.predict([regions[i] for i in np.flatnonzero(~mask)])
    return predictions


def select(regions, scores, width, height):
    """Use the V2.9G full-rectangle denominator and x/y tie order."""
    origins = grid(width, height)
    quota = min(len(origins), width * height // (5 * TILE ** 2))
    areas = {row.area_mm2 for row in regions}
    if (quota <= 0 or origins != [row.origin for row in regions]
            or len({row.specimen for row in regions}) != 1 or len(areas) != 1
            or not all(math.isfinite(a) and a > 0 for a in areas)
            or len(scores) != len(regions) or not all(math.isfinite(score) for score in scores)):
        raise ValueError("Invalid selection geometry, quota or ranking scores")
    ranked = sorted(zip(regions, scores, strict=True), key=lambda item: (-item[1], *item[0].origin))
    return sorted((row for row, _ in ranked[:quota]), key=lambda row: row.origin)


def _ranks(values):
    order = np.argsort(values, kind="stable")
    _, starts, counts = np.unique(values[order], return_index=True, return_counts=True)
    ranks = np.empty(len(order), dtype=np.float64)
    ranks[order] = np.repeat(starts + (counts - 1) / 2, counts)
    return ranks


def validation_report(panels, predictions):
    """Summarize grouped validation. Each panel is (width, height, regions, targets)."""
    rows = tuple(row for _, _, regions, _ in panels for row in regions)
    targets = np.concatenate([y for _, _, _, y in panels])
    estimates = np.asarray(predictions)
    if (targets.shape != (len(rows),) or estimates.shape != targets.shape
            or not np.isfinite(estimates).all() or not np.isfinite(targets).all()):
        raise ValueError("Validation panel and predictions do not align")
    rank_true, rank_pred = _ranks(targets), _ranks(estimates)
    spearman = (float(np.corrcoef(rank_true, rank_pred)[0, 1])
                if np.ptp(rank_true) and np.ptp(rank_pred) else None)
    total = dict.fromkeys(("ridge", "density", "oracle"), 0.)
    per_specimen = {}
    cursor = 0
    for width, height, regions, truth in panels:
        specimen = regions[0].specimen
        if specimen in per_specimen:
            raise ValueError("Duplicate source validation specimen")
        end = cursor + len(regions)
        candidate_scores = estimates[cursor:end]
        error_at = {row.origin: value for row, value in zip(regions, truth, strict=True)}
        scores_by_method = {"ridge": candidate_scores,
                            "density": [row.features[2] for row in regions], "oracle": truth}
        capture = {}
        for method, scores in scores_by_method.items():
            selected = select(regions, scores, width, height)
            capture[method] = float(sum(error_at[row.origin] for row in selected))
            total[method] += capture[method]
        per_specimen[specimen] = {"regions": len(regions), "errors": float(sum(truth)),
                                  "captured": capture, "mae": float(np.abs(candidate_scores - truth).mean()),
                                  "mae_zero": float(np.mean(truth))}
        cursor = end
    values, counts = np.unique(targets, return_counts=True)
    return {"n_specimens": len(per_specimen), "n_regions": len(rows),
            "fraction_nonzero": float(np.mean(targets > 0)),
            "error_distribution": dict(zip(map(int, values), map(int, counts), strict=True)),
            "mae": float(np.abs(estimates - targets).mean()), "mae_zero": float(np.mean(targets)),
            "spearman": spearman, "captured_error": total, "per_source_specimen": per_specimen}
