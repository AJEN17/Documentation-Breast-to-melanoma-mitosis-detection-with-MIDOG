"""Partial-label target training and one matched V2.9G update."""
import math
import time

import torch
from torch.nn import functional as F

from ._checks import require
from .detector import (TILE, Losses, assign_iou, box_iou, centers, corners, encode,
                       reference_loss, update_weights)


REACH = 25


def owned_rows(cell, horizontal, vertical):
    boxes = [r["local_box"] for r in cell["annotations"] if r["category"] == 1]
    rows = torch.tensor(boxes, dtype=torch.float32).reshape(-1, 4)
    if horizontal:
        rows[:, [0, 2]] = TILE - rows[:, [2, 0]]
    if vertical:
        rows[:, [1, 3]] = TILE - rows[:, [3, 1]]
    return rows


def target_assignment(anchors, boxes):
    """V2.8 IoU thresholds. V2.5 eroded-footprint background rule."""
    require(boxes.ndim == 2 and boxes.shape[1] == 4 and
            bool(torch.isfinite(boxes).all() and (boxes[:, 2:] > boxes[:, :2]).all()
                 and (boxes >= 0).all() and (boxes <= TILE).all()), "TARGET_BOX_GEOMETRY")
    support = corners(anchors)
    edge = 1 - 2 * REACH / TILE
    eligible = ((anchors[:, :2] >= -1) & (anchors[:, :2] < 1)).all(1)
    safe = eligible & (support[:, :2] >= -edge).all(1) & (support[:, 2:] <= edge).all(1)
    gt = centers(boxes[:, [1, 0, 3, 2]] * (2 / TILE) - 1)
    if len(gt):
        state = assign_iou(box_iou(anchors, gt))
        state[((state == -1) & ~safe) | ~eligible] = -2
    else:
        state = torch.where(safe, -1, -2)
    return state, gt


def target_loss(logits, offsets, assignments, anchors):
    classification, regression = [], []
    for scores, pred, (state, gt) in zip(logits, offsets, assignments, strict=True):
        active, positive = state >= -1, state >= 0
        selected = scores[active]
        one_hot = torch.stack((positive[active], torch.zeros_like(positive[active])), -1).to(selected.dtype)
        with torch.no_grad():
            p = selected.sigmoid()
            weight = (one_hot * (1 - p) + (1 - one_hot) * p).square() * ((1 - one_hot) * .25 + one_hot * .75)
        classification.append(F.binary_cross_entropy_with_logits(
            selected, one_hot, weight, reduction="sum") / positive.sum().clamp_min(1))
        regression.append(F.smooth_l1_loss(pred[positive], encode(gt[state[positive]], anchors[positive]))
                          if len(gt) else pred[positive].sum())
    return Losses(torch.stack(classification).mean(), torch.stack(regression).mean())


def forward_update(model, optimizer, source, target, anchors, cursor, total, device):
    started = time.monotonic()
    optimizer.zero_grad(set_to_none=True)
    sx, sy, fingerprints, _ = source.batch_at(cursor)
    losses = reference_loss(*model(sx.to(device)), [y.to(device) for y in sy], anchors)
    sum(losses).backward()
    source_values = [x.item() for x in losses]
    target_values, target_hash = None, None
    if target is not None:
        tx, ty, target_hash = target.batch_at(cursor)
        losses = target_loss(*model(tx.to(device)),
                             [(m.to(device), y.to(device)) for m, y in ty], anchors)
        sum(losses).backward()
        target_values = [x.item() for x in losses]
    gradient = torch.stack([p.grad.detach().norm() for p in model.parameters() if p.grad is not None]).norm().item()
    require(all(math.isfinite(x) for x in [*source_values, *(target_values or []), gradient]),
            "NONFINITE_UPDATE")
    rates, beta = update_weights(optimizer, cursor, total)
    if device == "mps":
        torch.mps.synchronize()
    return {"update": cursor + 1, "source_fingerprints": fingerprints, "target_schedule_sha256": target_hash,
            "source_loss": source_values, "target_loss": target_values, "gradient_norm": gradient,
            "learning_rates": rates, "beta1": beta, "seconds": time.monotonic() - started}
