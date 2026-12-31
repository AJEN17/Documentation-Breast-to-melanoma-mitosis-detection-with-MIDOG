"""Whole-ROI candidate suppression used in V2.8 and V2.9G."""
import numpy as np

from .point_metrics import distance_nms


def select_centres(records, mode):
    if mode == "historical":
        candidates = [p for p in records if p[2] > .4]
        # Published NumPy descending reversed tie order. Apply its order
        # explicitly then pass unique rank priorities to the stable matcher.
        order = np.argsort(np.asarray([p[2] for p in candidates]))[::-1]
        candidates = [candidates[i] for i in order]
        priority = list(range(len(candidates), 0, -1))
    else:
        candidates = [p for p in records if p[2] > .05]
        priority = [p[2] for p in candidates]
    ids = distance_nms([p[:2] for p in candidates], priority, 25.)
    return [candidates[i] for i in ids]
