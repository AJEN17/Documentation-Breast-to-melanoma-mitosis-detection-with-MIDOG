# Train the mitosis detector

[Code overview](README.md) · [Experimental results](../RESULTS.md) · [CE study](../docs/experiments/06-current-count-error.md)

Start with [train.py](train.py). It runs a fit and writes the optimizer log and model checkpoints. The [training module](midog_ce/training.py) uses the V2.8 source batch and update code. For V2.9G it also uses the original target crop ordering, flip seeds, partial-label masks and source-plus-target update.

## Recipes used in the study

| Recipe | What it trains | Updates and batch size |
| --- | --- | --- |
| `v2.8` | The original breast-trained RetinaNet. The study selected checkpoint Z at update 6,840. | 15,200 updates. Twelve breast crops per update. |
| `auxiliary` | The separate breast detector used to produce source holdout predictions for the count-error model. | Stop at 5,670 on the 12,600-update schedule. Twelve breast crops per update. |
| `adapt --arm A` | Source-only continuation from Z. | 500 updates. Six breast crops per update. |
| `adapt --arm B`, `C` or `CE` | Adaptation from Z on the reviewed regions already selected by random, density or frozen Ridge. | 500 updates. Six breast crops plus six reviewed melanoma crops per update. |

For the recorded fits, the original V2.8 source data had 102 specimens and the auxiliary fit used 84. Both source recipes use the V2.8 training augmentations and Adam schedule. Adaptation freezes the BatchNorm statistics. It uses the same source crops for a given seed across arms, with target loss weight 1.0 when present. The study used seeds 42 and 43 for adaptation. [Original fit settings and recovery notes](../docs/experiments/06-current-count-error.md#3-training-deviations-and-final-scoring)

## Try the actual trainer with invented data

Run from the repository root on a machine with Python 3.11–3.13.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r code/requirements-detector.txt
python code/make_training_example.py runs/training-example
python code/train.py --recipe auxiliary --device cpu --updates 1 \
  --manifest runs/training-example/source.json --out runs/training-example/source-fit
python code/train.py --recipe adapt --arm CE --device cpu --updates 1 \
  --manifest runs/training-example/adapt.json --out runs/training-example/ce-fit
```

The first run saves a checkpoint. The second loads it and exercises the same training code on a separate invented reviewed cell. The `--updates 1` cap makes these small checks. Each still uses its recipe’s actual schedule horizon and batch sizes. The generated images and outputs live in the ignored `runs/` folder. Use a fresh directory for each run.

## Train on your own authorized inputs

Write a JSON manifest containing `source`, a list of uniquely named images with mitosis boxes. Boxes are `[left, top, right, bottom]` in native pixels. All paths are relative to the manifest file unless you supply an absolute path. Here is an example of the two input blocks used by adaptation.

```json
{
  "source": [
    {"id": "breast-01", "image": "images/breast-01.tiff", "boxes": [[235, 235, 261, 261]]}
  ],
  "target": [
    {
      "id": "melanoma-01", "image": "images/melanoma-01.tiff",
      "cells": [
        {
          "bounds": [0, 0, 512, 512],
          "review_complete": true,
          "annotations": [{"category": 1, "local_box": [235, 235, 261, 261]}]
        }
      ]
    }
  ],
  "checkpoint": "checkpoints/Z.pt",
  "normalization": {"mean": [0.67, 0.48, 0.60], "std": [0.15, 0.15, 0.15]}
}
```

The numbers above are examples. Use your real, permitted annotations and the correct normalization. The full role lists are longer. For exact crop scheduling, IDs must also match the original source filenames or target cell ID prefixes because the names enter the deterministic schedules.

- **Breast fit.** Include `source` and the exact `initializer` for a historical-style fit. The initializer can be the pinned legacy ResNet-18 file or a modern ResNet-18 tensor state dictionary. For the original legacy archive use `"initializer_format": "legacy"`. If you omit `normalization`, the trainer computes the same image-weighted tissue mean and standard deviation from the supplied source images. The V2.8 recipe also accepts a distinct `calibration` list with the same image fields plus `spacing_um: [x, y]` for selecting the best ranked-AP checkpoint. The auxiliary recipe saves its committed terminal checkpoint.
- **Continuation.** Include `checkpoint`, the Z `normalization` and the same `source` list in every arm. Arm A uses only those fields. B, C and CE also need the correct `target` list of previously reviewed cells. `bounds` are native 512 × 512 grid coordinates. `local_box` is relative to a cell. An empty reviewed cell has `review_complete: true` and an empty `annotations` list. Include only tissue you have permission to train on.

```sh
python code/train.py --recipe v2.8 --device mps --manifest breast-fit.json --out runs/breast-fit
python code/train.py --recipe auxiliary --device mps --manifest auxiliary-fit.json --out runs/auxiliary-fit
python code/train.py --recipe adapt --arm CE --seed 43 --device mps \
  --manifest ce-fit.json --out runs/ce43
```

The public runner writes `last.pt`, `updates.jsonl` and `completion.json`. For V2.8 with a calibration list it also records calibration AP and saves `best.pt` when AP improves. It records the input manifest hash and refuses to overwrite a run folder. The original study launchers also performed private cohort authentication, data confinement and checkpoint recovery. Those launchers and their private bindings stay in the project archive. This version opens the supplied paths directly and runs the same model, crop, optimizer and loss recipes without the owner-specific wrappers. It should be used only with inputs that the caller can legitimately use. [Source map](SOURCE_MAP.json)
