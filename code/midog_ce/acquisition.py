"""Random (B) and retained score-mass density (C) selection controls."""
import math

import numpy as np

from .postprocess import select_centres
from .selector import TILE
from ._checks import require


def acquisition(geometry, predictions, draw):
    """Complete x-major V2.5 grid, identical quotas, ranked whole-ROI candidates."""
    names = {r["filename"] for r in geometry}
    require(len(names) == len(geometry) and names == set(predictions), "ACQUISITION_SCOPE")
    output = {"B": [], "C": []}
    for roi in sorted(geometry, key=lambda r: r["id"]):
        w, h = roi["width"], roi["height"]
        sx, sy = roi["spacing_um"]
        area = TILE ** 2 * sx * sy / 1e6
        grid = [(x, y) for x in range(0, w - TILE + 1, TILE) for y in range(0, h - TILE + 1, TILE)]
        k = min(len(grid), w * h // (5 * TILE ** 2))
        require(0 < k and 5 * k * TILE ** 2 <= w * h and math.isfinite(area) and area > 0,
                "INVALID_ACQUISITION_BUDGET")
        masses = dict.fromkeys(grid, 0.)
        for x, y, score, *_ in select_centres(predictions[roi["filename"]], "harmonized"):
            cell = (int(x // TILE) * TILE, int(y // TILE) * TILE)
            if cell in masses:
                masses[cell] += score
        rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence([draw, roi["id"], 101])))
        ordering = {
            "B": sorted(grid[i] for i in rng.choice(len(grid), size=k, replace=False)),
            "C": sorted(sorted(grid, key=lambda p: (-masses[p] / area, *p))[:k]),
        }
        for arm, selected in ordering.items():
            cells = [{"id": f"{roi['id']}-{x}-{y}", "bounds": [x, y, x + TILE, y + TILE]} for x, y in selected]
            output[arm].append({**roi, "cells": cells, "selected_area_mm2": k * area,
                                "eligible_cells": len(grid), "roi_area_mm2": w * h * sx * sy / 1e6})
    return output
