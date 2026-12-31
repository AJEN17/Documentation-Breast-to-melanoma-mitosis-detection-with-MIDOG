"""Tiled, label-blind export for a caller-supplied image and model."""
from PIL import Image
import torch
from torchvision.ops import nms as torchvision_nms

from .crops import TILE, normalize, tensor
from .detector import box_iou, centers, scored_boxes


def starts(length, mode):
    if length < TILE:
        raise ValueError("ROI smaller than a native tile")
    if mode == "historical":
        return [min(i, length-TILE) for i in range(0, length, 460)]
    positions = list(range(0, length-TILE+1, 460))
    if positions[-1] != length-TILE:
        positions.append(length-TILE)
    return positions


def tile_origins(w, h, mode):
    xs, ys = starts(w, mode), starts(h, mode)
    if mode == "historical":
        return [(x,y) for x in xs for y in ys]
    return [(x,y) for y in ys for x in xs]


def box_nms_frozen_order(boxes, scores):
    # Use sortable integer ranks to preserve prediction-order tie handling
    # even if the backend's operator breaks equal-score ties differently.
    order = scores.argsort(descending=True, stable=True)
    ranks = torch.empty_like(scores)
    ranks[order] = torch.arange(len(order), 0, -1, dtype=scores.dtype)
    return torchvision_nms(boxes, ranks, .4)


def historical_box_nms(boxes, scores):
    # Input is normalized YXYX, with the upstream epsilon in that scale.
    boxes = centers(boxes)
    order = scores.argsort(descending=True)
    retained = []
    while len(order):
        selected, others = order[:1], order[1:]
        retained.append(selected)
        order = others[box_iou(boxes[others], boxes[selected]).flatten() <= .4]
    return torch.cat(retained) if retained else order


@torch.inference_mode()
def export_roi(model, image_path, spacing, stats, device, anchors, *, mode):
    historical = mode == "historical"
    floor = .5 if historical else .05
    nms = historical_box_nms if historical else box_nms_frozen_order
    cpu_anchors = anchors.cpu()
    raw = []
    discarded = 0
    with Image.open(image_path) as original:
        image = original.convert("RGB")
        w, h = image.size
        origins = tile_origins(w, h, mode)
        for j in range(0,len(origins),12):
            picked = origins[j:j+12]
            batch = torch.stack([normalize(tensor(image.crop((x, y, x+TILE, y+TILE))),stats)
                                 for x,y in picked]).to(device)
            logits, offsets = model(batch)
            for (x,y), scores, delta in zip(picked, logits.cpu(), offsets.cpu(), strict=True):
                b, s, _ = scored_boxes(scores, delta, cpu_anchors, floor, normalized=historical)
                if not torch.isfinite(b).all() or not torch.isfinite(s).all():
                    raise ValueError("Non-finite native emitter outputs")
                midpoints = (b[:, :2] + b[:, 2:]) / 2
                if historical:
                    midpoints = (midpoints.flip(-1) + 1) * (TILE / 2)
                for k in nms(b,s).tolist():
                    cx,cy=midpoints[k].tolist()
                    if 0<=cx+x<w and 0<=cy+y<h:
                        raw.append([cx+x,cy+y,float(s[k]),x,y])
                    else:
                        discarded += 1
    return {"file":image_path.name,"spacing_um":spacing,"dimensions":[w,h],"raw_predictions":raw,
            "discarded_out_of_bounds":discarded,"labels_read":False,"emitter":mode,"tile_count":len(origins)}
