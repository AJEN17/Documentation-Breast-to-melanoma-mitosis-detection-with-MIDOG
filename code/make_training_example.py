"""Write two small training manifests and three invented images to a new folder."""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw


def make_example(folder):
    folder.mkdir(mode=0o700, parents=True, exist_ok=False)
    boxes = [[235, 235, 261, 261]]
    colors = [(175, 128, 160), (185, 142, 174), (160, 100, 130)]
    for name, color in zip(("breast-1", "breast-2", "target-1"), colors, strict=True):
        image = Image.new("RGB", (512, 512), color)
        ImageDraw.Draw(image).ellipse(boxes[0], fill=(80, 50, 74))
        image.save(folder / f"{name}.png")
    source = [{"id": f"breast-{i}", "image": f"breast-{i}.png", "boxes": boxes} for i in (1, 2)]
    stats = {"mean": [.67, .48, .60], "std": [.15, .15, .15]}
    target = [{"id": "target-1", "image": "target-1.png", "cells": [
        {"bounds": [0, 0, 512, 512], "review_complete": True,
         "annotations": [{"category": 1, "local_box": boxes[0]}]},
    ]}]
    for name, spec in (("source", {"source": source, "normalization": stats}),
                       ("adapt", {"source": source, "normalization": stats,
                                  "checkpoint": "source-fit/last.pt", "target": target})):
        (folder / f"{name}.json").write_text(json.dumps(spec, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    make_example(args.folder)


if __name__ == "__main__":
    main()
