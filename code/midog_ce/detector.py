"""Modern PyTorch port of the MIDOG++ microscopy detector (V2.7/V2.8).

Derived from MIDOG++ (MIT) and the FastAI-era implementation (Apache-2.0).
The public constructor accepts an optional in-memory ResNet-18 state dict.
"""
from typing import NamedTuple

import torch
from torch import nn
from torch.nn import functional as F
from torchvision.models import resnet18

TILE = 512
SCALES = (.2, .4, .6, .8, 1.)


def conv(in_channels, out_channels, kernel=3, stride=1):
    layer = nn.Conv2d(in_channels, out_channels, kernel, stride, kernel // 2)
    nn.init.kaiming_normal_(layer.weight)
    nn.init.zeros_(layer.bias)
    return layer


class MicroscopyRetinaNet(nn.Module):
    def __init__(self, initializer=None):
        super().__init__()
        backbone = resnet18(weights=None)
        if initializer is not None:
            # Old official weights omit the BatchNorm num_batches_tracked field.
            # PyTorch's legacy BatchNorm state migration fills it under strict load.
            backbone.load_state_dict(initializer, strict=True)
        self.encoder = nn.Sequential(*list(backbone.children())[:-2])
        self.c5top5 = conv(512, 128, 1)
        self.c5top6 = conv(512, 128, stride=2)
        self.p6top7 = nn.Sequential(nn.ReLU(), conv(128, 128, stride=2))
        self.merges = nn.ModuleList((conv(256, 128, 1), conv(128, 128, 1)))
        self.smoothers = nn.ModuleList(conv(128, 128) for _ in range(3))
        self.classifier = self.head(2, -4.)
        self.box_regressor = self.head(4, 0.)

    @staticmethod
    def head(channels, bias):
        layers = [layer for _ in range(3) for layer in (conv(128, 128), nn.ReLU())]
        final = conv(128, len(SCALES) * channels)
        nn.init.zeros_(final.weight)
        nn.init.constant_(final.bias, bias)
        return nn.Sequential(*layers, final)

    def forward(self, x):
        c3 = self.encoder[:6](x)
        c4 = self.encoder[6](c3)
        c5 = self.encoder[7](c4)
        p5 = self.c5top5(c5)
        p6 = self.c5top6(c5)
        p7 = self.p6top7(p6)
        p4 = self.merges[0](c4) + F.interpolate(p5, scale_factor=2, mode="nearest")
        p3 = self.merges[1](c3) + F.interpolate(p4, scale_factor=2, mode="nearest")
        maps = [self.smoothers[0](p3), self.smoothers[1](p4), self.smoothers[2](p5), p6, p7]
        selected = [p for p in maps if p.shape[-1] == 32]
        if len(selected) != 1 or selected[0].shape[-2:] != (32, 32):
            raise ValueError("Expected the single verified 32 × 32 map for 512-pixel input")
        feature = selected[0]
        logits = self.classifier(feature).permute(0, 2, 3, 1).reshape(x.shape[0], 5120, 2)
        offsets = self.box_regressor(feature).permute(0, 2, 3, 1).reshape(x.shape[0], 5120, 4)
        return logits, offsets


def reference_anchors(device="cpu"):
    # Normalized center-y, center-x, height, width. Flatten y, x, then scale.
    axis = torch.linspace(-1 + 1 / 32, 1 - 1 / 32, 32, dtype=torch.float32)
    cy, cx = torch.meshgrid(axis, axis, indexing="ij")
    centers = torch.stack((cy, cx), -1).reshape(-1, 1, 2).expand(1024, 5, 2)
    sizes = (torch.tensor(SCALES, dtype=torch.float32) * (2 / 32) * 4)
    dimensions = sizes.view(1, 5, 1).expand(1024, 5, 2)
    return torch.cat((centers, dimensions), -1).reshape(5120, 4).contiguous().to(device)


def corners(center_boxes):
    middle, size = center_boxes[..., :2], center_boxes[..., 2:]
    return torch.cat((middle - size / 2, middle + size / 2), -1)


def centers(corner_boxes):
    first, last = corner_boxes[..., :2], corner_boxes[..., 2:]
    return torch.cat(((first + last) / 2, last - first), -1)


def encode(targets, anchors):
    offset = (targets[:, :2] - anchors[:, :2]) / anchors[:, 2:]
    scale = torch.log(targets[:, 2:] / anchors[:, 2:] + 1e-8)
    return torch.cat((offset, scale), -1) / targets.new_tensor((.1, .1, .2, .2))


def decode(offsets, anchors):
    shifts = offsets * offsets.new_tensor((.1, .1, .2, .2))
    position = anchors[:, :2] + shifts[:, :2] * anchors[:, 2:]
    size = anchors[:, 2:] * shifts[:, 2:].exp()
    return torch.cat((position, size), -1)


def box_iou(left, right):
    a, b = corners(left), corners(right)
    low = torch.maximum(a[:, None, :2], b[None, :, :2])
    high = torch.minimum(a[:, None, 2:], b[None, :, 2:])
    intersection = (high - low).clamp_min(0).prod(-1)
    union = left[:, 2:].prod(-1)[:, None] + right[:, 2:].prod(-1)[None, :] - intersection
    return intersection / (union + 1e-8)


def assign_iou(ious):
    if ious.shape[1] == 0:
        return torch.full((ious.shape[0],), -2, dtype=torch.long, device=ious.device)
    best, indices = ious.max(dim=1)
    return torch.where(best > .5, indices, torch.where(best < .4, -1, -2))


def targets_for_loss(rows, padded_length):
    boxes = rows.new_zeros((padded_length, 4))
    labels = torch.zeros(padded_length, dtype=torch.long, device=rows.device)
    if len(rows):
        boxes[-len(rows):] = rows[:, [1, 0, 3, 2]] * (2 / TILE) - 1
        labels[-len(rows):] = rows[:, 4].long()
    foreground = labels == 1
    if foreground.any():
        boxes, labels = boxes[foreground], labels[foreground]
    return centers(boxes), labels


class Losses(NamedTuple):
    classification: torch.Tensor
    regression: torch.Tensor


def reference_loss(logits, offsets, targets, anchors):
    classifications, regressions = [], []
    padded_length = max(map(len, targets))
    for scores, pred, rows in zip(logits, offsets, targets, strict=True):
        gt, label = targets_for_loss(rows, padded_length)
        match = assign_iou(box_iou(anchors, gt))
        positive = match >= 0
        active = match >= -1
        matched_labels = torch.cat((label.new_zeros(1), label))[match[active] + 1]
        one_hot = torch.stack((matched_labels == 1, matched_labels == 2), -1).to(scores.dtype)
        selected = scores[active]
        # Historical Variable detaches the modulation before BCE.
        with torch.no_grad():
            p = selected.sigmoid()
            mod = one_hot * (1 - p) + (1 - one_hot) * p
            alpha = (1 - one_hot) * .25 + one_hot * .75
            weight = mod.square() * alpha
        classifications.append(F.binary_cross_entropy_with_logits(
            selected, one_hot, weight, reduction="sum") / positive.sum().clamp_min(1))
        pos_pred = pred[positive]
        if len(pos_pred):
            regressions.append(F.smooth_l1_loss(pos_pred, encode(gt[match[positive]], anchors[positive])))
        else:
            regressions.append(pred.new_zeros(()))
    return Losses(torch.stack(classifications).mean(), torch.stack(regressions).mean())


def scored_boxes(logits, offsets, anchors, floor, *, normalized=False):
    scores, channels = logits.sigmoid().max(-1)
    keep = scores > floor
    decoded = corners(decode(offsets[keep], anchors[keep])).clamp(-1, 1)
    boxes = decoded if normalized else (decoded[:, [1, 0, 3, 2]] + 1) * (TILE / 2)
    return boxes, scores[keep], channels[keep]


def one_cycle(completed, total):
    """LR relative to group peak and beta1 before the next optimizer step."""
    warm = int(total * .3)
    if completed <= warm:
        frac = completed / warm
        start, end, first_mom, last_mom = .04, 1., .95, .85
    else:
        frac = (completed - warm) / (total - warm)
        start, end, first_mom, last_mom = 1., 1 / 250_000, .85, .95
    import math
    weight = (1 + math.cos(math.pi * frac)) / 2
    return end + (start - end) * weight, last_mom + (first_mom - last_mom) * weight


def make_optimizer(model):
    return torch.optim.Adam([
        {"params": model.encoder.parameters(), "peak_lr": 5e-5},
        {"params": [p for name, p in model.named_parameters() if not name.startswith("encoder.")],
         "peak_lr": 5e-4},
    ], lr=0., betas=(.95, .99), weight_decay=0., foreach=False, fused=False)


@torch.no_grad()
def update_weights(optimizer, completed, total):
    factor, beta1 = one_cycle(completed, total)
    rates = []
    for group in optimizer.param_groups:
        rate = group["peak_lr"] * factor
        group["lr"] = rate
        group["betas"] = (beta1, .99)
        for parameter in group["params"]:
            parameter.mul_(1 - .01 * rate)
        rates.append(rate)
    optimizer.step()
    return rates, beta1
