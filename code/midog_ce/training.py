"""Portable training for the V2.8, auxiliary breast and V2.9G-CE recipes."""
from collections import OrderedDict
from dataclasses import dataclass
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import random
import time

import numpy as np
from PIL import Image
import torch

from .adaptation import forward_update as adaptation_update, owned_rows, target_assignment
from .crops import Crops, normalize, sky_stats, tensor
from .detector import (TILE, MicroscopyRetinaNet, make_optimizer, reference_anchors,
                       reference_loss, update_weights)
from .inference import export_roi
from .initializer import load_initializer
from .postprocess import select_centres
from .ranked_ap import point_ap


@dataclass(frozen=True)
class Recipe:
    horizon: int
    updates: int
    source_slots: int
    target_slots: int = 0
    calibration_epochs: tuple = ()


RECIPES = {
    "v2.8": Recipe(15200, 15200, 12, calibration_epochs=(5, 10, 15, 20, 30, 40, 50, 60,
                                                        *range(70, 201, 10))),
    "auxiliary": Recipe(12600, 5670, 12),
    "adapt": Recipe(500, 500, 6, target_slots=6),
}


def _json(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n"


def _seed(seed, device):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if device == "mps":
        if not torch.backends.mps.is_available():
            raise ValueError("MPS is unavailable on this host")
        if (os.environ.get("PYTORCH_ENABLE_MPS_FALLBACK", "0") != "0"
                or os.environ.get("PYTORCH_MPS_FAST_MATH", "0") != "0"):
            raise ValueError("Use the original MPS settings with fallback and fast math off")
        torch.mps.manual_seed(seed)


def _sync(device):
    if device == "mps":
        torch.mps.synchronize()


def source_update(model, optimizer, crops, anchors, completed, total, device):
    """The V2.8 source update used by both breast-only initial fits."""
    started = time.perf_counter()
    inputs, targets, fingerprints, names = crops.batch_at(completed)
    inputs, targets = inputs.to(device), [target.to(device) for target in targets]
    _sync(device)
    load = time.perf_counter() - started
    optimizer.zero_grad(set_to_none=True)
    logits, offsets = model(inputs)
    losses = reference_loss(logits, offsets, targets, anchors)
    (losses.classification + losses.regression).backward()
    gradients = [p.grad.detach().norm() for p in model.parameters() if p.grad is not None]
    norm = torch.stack(gradients).norm().item()
    classification, regression = (loss.item() for loss in losses)
    if not all(map(math.isfinite, (classification, regression, norm))):
        raise ValueError("NONFINITE_TRAINING_UPDATE")
    rates, beta = update_weights(optimizer, completed, total)
    _sync(device)
    return {"update": completed + 1, "time_seconds": time.perf_counter() - started,
            "load_seconds": load, "classification": classification, "regression": regression,
            "gradient_norm": norm, "learning_rates": rates, "beta1": beta,
            "crop_fingerprints": fingerprints, "source_files": names}


def normalization(paths):
    samples = []
    for path in paths.values():
        with Image.open(path) as image:
            samples.append(sky_stats(np.asarray(image.convert("RGB"))))
    return {"mean": np.mean([mean for _, mean, _ in samples], axis=0).tolist(),
            "std": np.mean([std for _, _, std in samples], axis=0).tolist()}


def _check_boxes(boxes, width, height):
    for x0, y0, x1, y1 in boxes:
        if not (0 <= x0 < x1 <= width and 0 <= y0 < y1 <= height):
            raise ValueError("A box falls outside its declared pixel frame")


def _images(rows, base):
    result = {row["id"]: (base / row["image"]).resolve(strict=True) for row in rows}
    if len(result) != len(rows) or len(set(result.values())) != len(result):
        raise ValueError("Each specimen needs a distinct ID and image")
    sizes = {}
    for name, path in result.items():
        with Image.open(path) as image:
            if min(image.size) < TILE:
                raise ValueError("Images must contain a complete native 512 × 512 crop")
            sizes[name] = image.size
    return result, sizes


class TargetCrops:
    """V2.9G region cycling, flips and mask assignment for reviewed cells."""

    def __init__(self, rows, paths, sizes, stats, anchors, seed, slots):
        self.cells = []
        self.masks = {}
        self.images, self.stats, self.seed, self.slots = paths, stats, seed, slots
        self.cache = OrderedDict()
        self.cycle, self.order = None, None
        any_positive = False
        for row in rows:
            name = row["id"]
            width, height = sizes[name]
            for cell in row["cells"]:
                x, y, x1, y1 = cell["bounds"]
                if (cell.get("review_complete") is not True or type(x) is not int or type(y) is not int
                        or x % TILE or y % TILE or (x1, y1) != (x + TILE, y + TILE)):
                    raise ValueError("Use only reviewed, complete native grid cells")
                _check_boxes([cell["bounds"]], width, height)
                cid = f"{name}-{x}-{y}"
                if cid in self.masks:
                    raise ValueError("Duplicate reviewed training cell")
                if any(a["category"] not in (1, 2) for a in cell["annotations"]):
                    raise ValueError("Unexpected annotation category")
                _check_boxes([a["local_box"] for a in cell["annotations"]], TILE, TILE)
                assignments = {}
                for h, v in ((False, False), (False, True), (True, False), (True, True)):
                    state, gt = target_assignment(anchors, owned_rows(cell, h, v))
                    if not (state >= -1).any() or len(state[state >= 0].unique()) != len(gt):
                        raise ValueError("Invalid anchor supervision in a reviewed cell")
                    any_positive |= bool(len(gt))
                    assignments[h, v] = state, gt
                self.masks[cid] = assignments
                self.cells.append((cid, name, cell["bounds"]))
        if not any_positive:
            raise ValueError("Target adaptation requires at least one reviewed positive")
        self.cells.sort()

    def crop(self, index):
        cycle, position = divmod(index, len(self.cells))
        if cycle != self.cycle:
            self.order = np.random.default_rng(np.random.SeedSequence([self.seed, 302, cycle])).permutation(len(self.cells))
            self.cycle = cycle
        cid, name, bounds = self.cells[self.order[position]]
        h, v = map(bool, np.random.default_rng(np.random.SeedSequence([self.seed, 303, index])).integers(0, 2, size=2))
        if name not in self.cache:
            if len(self.cache) == 2:
                self.cache.popitem(last=False)[1].close()
            with Image.open(self.images[name]) as original:
                self.cache[name] = original.convert("RGB")
        self.cache.move_to_end(name)
        image = tensor(self.cache[name].crop(bounds))
        if h:
            image = image.flip(2)
        if v:
            image = image.flip(1)
        return normalize(image, self.stats), self.masks[cid][h, v], [cid, h, v]

    def batch_at(self, cursor):
        batches = [self.crop(cursor * self.slots + i) for i in range(self.slots)]
        images, targets, fingerprints = zip(*batches, strict=True)
        return torch.stack(images), targets, sha256(_json(fingerprints).encode("ascii")).hexdigest()


def _check_roles(*roles):
    names = [name for role in roles for name in role]
    paths = [path for role in roles for path in role.values()]
    if len(names) != len(set(names)) or len(paths) != len(set(paths)):
        raise ValueError("Source training, calibration and target training must be disjoint")


def _calibrate(model, anchors, rows, paths, stats, device):
    """Reproduce the V2.8 ranked-AP checkpoint selection quantity."""
    model.eval()
    cases = []
    try:
        for row in sorted(rows, key=lambda item: item["id"]):
            spacing = row["spacing_um"]
            record = export_roi(model, paths[row["id"]], spacing, stats, device, anchors, mode="harmonized")
            centres = [((x0+x1)/2, (y0+y1)/2) for x0, y0, x1, y1 in row["boxes"]]
            cases.append({"gt_xy": centres, "spacing_um": spacing,
                          "predictions": select_centres(record["raw_predictions"], "harmonized")})
        return point_ap(cases)
    finally:
        model.train()


def _checkpoint(path, model, optimizer, completed, stats, info):
    temporary = path.with_suffix(".tmp")
    with temporary.open("xb") as file:
        torch.save({"model": model.state_dict(), "optimizer": optimizer.state_dict(),
                    "completed": completed, "normalization": stats, **info}, file)
        file.flush()
        os.fsync(file.fileno())
    temporary.replace(path)


def train(manifest, out, *, recipe, arm=None, seed=42, device="mps", updates=None, checkpoint_every=None):
    """Fit a detector using only the caller's manifest and a fresh output folder."""
    cfg = RECIPES[recipe]
    budget = cfg.updates if updates is None else updates
    if not 0 < budget <= cfg.updates or (checkpoint_every is not None and checkpoint_every < 1):
        raise ValueError("Invalid update or checkpoint limit")
    content = manifest.read_bytes()
    spec, base = json.loads(content), manifest.parent
    source_rows = spec["source"]
    target_rows, cal_rows = spec.get("target", []), spec.get("calibration", [])
    adapt = recipe == "adapt"
    if adapt:
        if (arm not in {"A", "B", "C", "CE"} or bool(target_rows) != (arm != "A") or cal_rows
                or "checkpoint" not in spec or "initializer" in spec):
            raise ValueError("Adaptation needs Z weights, an arm and only that arm's training inputs")
    elif arm is not None or target_rows or "checkpoint" in spec or (cal_rows and recipe != "v2.8"):
        raise ValueError("The breast fit has its own initializer and no target training inputs")
    source_paths, source_sizes = _images(source_rows, base)
    target_paths, target_sizes = _images(target_rows, base)
    cal_paths, cal_sizes = _images(cal_rows, base)
    _check_roles(source_paths, target_paths, cal_paths)
    boxes = {row["id"]: row["boxes"] for row in source_rows}
    for name, labels in boxes.items():
        _check_boxes(labels, *source_sizes[name])
    for row in cal_rows:
        _check_boxes(row["boxes"], *cal_sizes[row["id"]])
        if len(row["spacing_um"]) != 2 or not all(math.isfinite(s) and s > 0 for s in row["spacing_um"]):
            raise ValueError("Calibration needs both positive native spacing values")
    if not source_paths or (adapt and "normalization" not in spec):
        raise ValueError("Training needs source images. Adaptation also needs the Z normalization.")
    stats = spec["normalization"] if "normalization" in spec else normalization(source_paths)
    if any(len(stats[k]) != 3 or not all(math.isfinite(v) for v in stats[k]) for k in ("mean", "std")) or min(stats["std"]) <= 0:
        raise ValueError("Expected finite RGB means and positive standard deviations")
    _seed(seed, device)
    initializer = None
    if "initializer" in spec:
        path = base / spec["initializer"]
        default_format = "legacy" if path.suffix == ".tar" or path.name == "resnet18-5c106cde.pth" else "state_dict"
        initializer_format = spec.get("initializer_format", default_format)
        if initializer_format not in {"legacy", "state_dict"}:
            raise ValueError("Initializer format must be legacy or state_dict")
        initializer = (load_initializer(path) if initializer_format == "legacy"
                       else torch.load(path, map_location="cpu", weights_only=True))
    model = MicroscopyRetinaNet(initializer)
    if adapt:
        weights = torch.load(base / spec["checkpoint"], map_location="cpu", weights_only=True)
        model.load_state_dict(weights.get("model", weights), strict=True)
    model.to(device).train(not adapt)
    optimizer = make_optimizer(model)
    source = Crops(boxes, source_paths, stats, seed=seed, repeats=9, physical_batch=cfg.source_slots)
    if not source.used:
        raise ValueError("Source crops cannot fill one batch")
    anchors = reference_anchors(device)
    target = (TargetCrops(target_rows, target_paths, target_sizes, stats, reference_anchors(), seed, cfg.target_slots)
              if target_rows else None)
    epoch_updates = source.used // source.batch
    period = checkpoint_every or (50 if adapt else epoch_updates)
    info = {"recipe": recipe, "arm": arm, "device": device, "seed": seed, "schedule_updates": cfg.horizon,
            "source_slots": cfg.source_slots, "target_slots": cfg.target_slots if target else 0,
            "manifest_sha256": sha256(content).hexdigest()}
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    best_ap = None
    with (out / "updates.jsonl").open("x", buffering=1) as log:
        for cursor in range(budget):
            if adapt:
                row = adaptation_update(model, optimizer, source, target, anchors, cursor, cfg.horizon, device)
            else:
                row = source_update(model, optimizer, source, anchors, cursor, cfg.horizon, device)
            log.write(_json(row))
            completed = cursor + 1
            epoch, inside = divmod(completed, epoch_updates)
            if cal_rows and not inside and epoch in cfg.calibration_epochs:
                ap = _calibrate(model, anchors, cal_rows, cal_paths, stats, device)
                with (out / "calibration.jsonl").open("a") as cal_log:
                    cal_log.write(_json({"epoch": epoch, "update": completed, "point_ap": ap}))
                if ap is not None and (best_ap is None or ap > best_ap):
                    _checkpoint(out / "best.pt", model, optimizer, completed, stats, info)
                    best_ap = ap
            if completed % period == 0 or completed == budget:
                _checkpoint(out / "last.pt", model, optimizer, completed, stats, info)
                print(f"Saved update {completed}/{budget}", flush=True)
    result = info | {"updates": budget, "checkpoint": "last.pt", "best_point_ap": best_ap}
    (out / "completion.json").write_text(_json(result))
    return result
