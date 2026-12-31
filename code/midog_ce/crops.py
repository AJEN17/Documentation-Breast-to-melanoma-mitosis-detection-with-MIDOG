"""Role-bound, native-pixel source crops and FastAI v1-compatible augmentation."""
from collections import OrderedDict
from dataclasses import asdict, dataclass
import hashlib
import json
import math
import random

import numpy as np
from PIL import Image
import torch
from torch.nn import functional as F

TILE = 512
axis = torch.linspace(-1, 1, TILE)
Y, X = torch.meshgrid(axis, axis, indexing="ij")
GRID = torch.stack((X, Y), -1)


@dataclass(frozen=True)
class Transform:
    dihedral: int
    warp: tuple | None
    rotation: float
    zoom: float
    zoom_row: float
    zoom_col: float
    brightness: float | None
    contrast: float


def draw_transform(rng):
    warp = tuple(rng.uniform(-.2, .2) for _ in range(4)) if rng.random() < .5 else None
    rotation = rng.uniform(-10., 10.) if rng.random() < .5 else 0.
    zoom = rng.uniform(1., 2.) if rng.random() < .5 else 1.
    brightness = rng.uniform(.25, .75) if rng.random() < .5 else None
    contrast = math.exp(rng.uniform(math.log(.5), math.log(2))) if rng.random() < .5 else 1.
    return Transform(rng.randrange(8), warp, rotation, zoom, rng.random(), rng.random(), brightness, contrast)


def apply_matrix(points, matrix):
    coordinates = points @ matrix[:, :2].T + matrix[:, 2]
    return coordinates[..., :2] / coordinates[..., 2:]


def warp_matrix(m):
    # Solve historical inverse-sampling homography H(target) = original.
    target = [(-1-m[3], -1-m[1]), (-1-m[2], 1+m[1]), (1+m[3], -1-m[0]), (1+m[2], 1+m[0])]
    original = [(-1, -1), (-1, 1), (1, -1), (1, 1)]
    a = []
    for (x,y), (u,v) in zip(target, original, strict=True):
        a += [[x,y,1,0,0,0,-u*x,-u*y], [0,0,0,x,y,1,-v*x,-v*y]]
    params = torch.linalg.solve(torch.tensor(a, dtype=torch.float32), torch.tensor(original).float().flatten())
    return torch.cat((params, params.new_ones(1))).reshape(3, 3)


def grid_and_boxes(boxes, tfm, *, sample_pixels=True):
    x = -1. if tfm.dihedral & 1 else 1.
    y = -1. if tfm.dihedral & 2 else 1.
    diagonal = [[0.,x,0.],[y,0.,0.],[0.,0.,1.]] if tfm.dihedral & 4 else [[x,0.,0.],[0.,y,0.],[0.,0.,1.]]
    angle = tfm.rotation * math.pi / 180
    c, s = math.cos(angle), math.sin(angle)
    r = torch.tensor([[c,-s,0.],[s,c,0.],[0.,0.,1.]])
    inv = 1 / tfm.zoom
    z = torch.tensor([[inv,0.,(1-inv)*(2*tfm.zoom_col-1)],
                      [0.,inv,(1-inv)*(2*tfm.zoom_row-1)],[0.,0.,1.]])
    affine = torch.tensor(diagonal) @ r @ z
    warp = warp_matrix(tfm.warp) if tfm.warp is not None else torch.eye(3)
    grid = apply_matrix(GRID, affine @ warp) if sample_pixels else None
    xyxy, labels = boxes[:, :4], boxes[:, 4:]
    pts = torch.stack((xyxy[:, [0,1]], xyxy[:, [2,1]], xyxy[:, [0,3]], xyxy[:, [2,3]]), dim=1)
    moved = apply_matrix(pts * (2 / TILE) - 1, torch.linalg.inv(affine @ warp)).clamp(-1, 1)
    xyxy = (torch.cat((moved.amin(1), moved.amax(1)), 1) + 1) * (TILE / 2)
    live = (xyxy[:, 2:] > xyxy[:, :2]).all(1)
    return grid, torch.cat((xyxy, labels), 1)[live]


def augment(image, boxes, tfm):
    grid, target = grid_and_boxes(boxes, tfm)
    image = F.grid_sample(image[None], grid[None], mode="bilinear", padding_mode="reflection",
                          align_corners=True)[0]
    if tfm.brightness is not None or tfm.contrast != 1:
        logit = image.clamp(1e-7, 1 - 1e-7).logit()
        if tfm.brightness is not None:
            logit += math.log(tfm.brightness / (1 - tfm.brightness))
        image = (logit * tfm.contrast).sigmoid()
    return image, target


def owned_boxes(boxes, x, y):
    out = []
    for left, top, right, bottom in boxes:
        if x < (left + right) / 2 < x + TILE and y < (top + bottom) / 2 < y + TILE:
            out.append([max(left-x, 0), max(top-y, 0), min(right-x, TILE), min(bottom-y, TILE), 1])
    if not out:
        out = [[0, 0, 1, 1, 0]]
    return torch.tensor(out, dtype=torch.float32)


def crop_origin(boxes, width, height, rng):
    if not boxes or rng.choice((True, False)):
        return rng.randint(0, width-TILE), rng.randint(0, height-TILE)
    left, top, _, _ = rng.choice(boxes)
    x, y = int(left - rng.randint(0, TILE)), int(top - rng.randint(0, TILE))
    return max(0, min(x, width-TILE)), max(0, min(y, height-TILE))


def sky_stats(rgb):
    sampled = rgb[::8, ::8].astype(np.float64)
    eligible = ((-np.log((sampled+1) / 256)).sum(axis=-1) >= .45) & (sampled.max(axis=-1) >= 16)
    selected = sampled[eligible] / 255.
    if not len(selected):
        raise ValueError("Empty tissue sample under frozen rule")
    return len(selected), selected.mean(axis=0).tolist(), selected.std(axis=0, ddof=0).tolist()


def tensor(rgb):
    return torch.from_numpy(np.array(rgb, copy=True)).permute(2, 0, 1).float().div_(255)


def normalize(image, stats):
    return (image - image.new_tensor(stats["mean"])[:,None,None]) / image.new_tensor(stats["std"])[:,None,None]


class Crops:
    def __init__(self, annotations, images, stats, seed=42, repeats=9, physical_batch=12):
        self.images = images
        self.boxes = annotations
        self.stats = stats
        self.seed = seed
        self.repeats = repeats
        self.batch = physical_batch
        self.used = len(images)*repeats // physical_batch * physical_batch
        self.cache = OrderedDict()
        self.cached_schedule = None

    def schedule(self, epoch):
        if self.cached_schedule is None or self.cached_schedule[0] != epoch:
            candidates = sorted(self.images) * self.repeats
            random.Random(f"V2.8/schedule/{self.seed}/{epoch}").shuffle(candidates)
            self.cached_schedule = epoch, candidates[:self.used], candidates[self.used:]
        return self.cached_schedule[1:]

    def image(self, name):
        if name not in self.cache:
            if len(self.cache) == 2:
                self.cache.popitem(last=False)[1].close()
            with Image.open(self.images[name]) as original:
                self.cache[name] = original.convert("RGB")
        self.cache.move_to_end(name)
        return self.cache[name]

    def crop(self, name, key, *, training):
        image = self.image(name)
        rng = random.Random(f"V2.8/crop/{self.seed}/{key}")
        x, y = crop_origin(self.boxes[name], *image.size, rng)
        rgb = tensor(image.crop((x, y, x+TILE, y+TILE)))
        native = owned_boxes(self.boxes[name], x, y)
        tfm = draw_transform(rng) if training else None
        patch, target = augment(rgb, native, tfm) if training else (rgb, native)
        fingerprint = hashlib.sha256(json.dumps([name, x, y, asdict(tfm) if tfm else None],
                                                sort_keys=True).encode()).hexdigest()
        return normalize(patch, self.stats), target, fingerprint, native

    def batch_at(self, cursor):
        epoch, inside = divmod(cursor*self.batch, self.used)
        names, _ = self.schedule(epoch)
        chosen = names[inside:inside+self.batch]
        crops = [self.crop(name, f"{epoch}/{inside+i}", training=True) for i,name in enumerate(chosen)]
        images, boxes, fingerprints, _ = zip(*crops)
        return torch.stack(images), list(boxes), list(fingerprints), chosen
