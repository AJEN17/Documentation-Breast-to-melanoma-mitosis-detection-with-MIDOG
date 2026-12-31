# Reproducibility and compute

[Overview](../README.md) · [Methods](methods.md) · [GitHub upload guide](../GITHUB_UPLOAD_GUIDE.md)

## Reproduce the public materials

The documentation and charts use the compact CSV files committed here. Python 3.10+ is sufficient for the example and basic validator. Matplotlib is needed only to regenerate the plots.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-figures.txt
python scripts/demo.py
python scripts/validate_docs.py
python scripts/make_figures.py
```

The demo runs on CPU using two invented references and two prediction sets. It illustrates false positives, missed references and count cancellation. No image, detector, checkpoint or protected path is needed. It demonstrates the concepts separately from the official scientific scorer. The figure script uses the included result tables. The published JPEG comes from the original paper.

For source provenance, locate the digest and archive pointer in [provenance.json](../results/provenance.json). The underlying owner-held result archives and scientific checkpoints were intentionally omitted. The source field in the public dataset identifies that evidence. You can reproduce the public figures from the included tables. Full scientific execution requires matching data and checkpoint identities, owner-authorized data access, the frozen code, stage-specific receipts, and the correct runtime. The public demo and figures run without any owner credentials.

## Run the research code

The [training guide](../code/TRAINING.md) shows how to fit the detector and save a checkpoint. The [code guide](../code/README.md) also shows how to run selector and scorer checks on invented inputs. It also maps the main files to the published result tables. The verified public package includes the core methods. The exact training runs still require the owner-held study inputs and execution packages.

## Trace the completed CE results

The original run order was auxiliary fit and export → source validation and all-18 Ridge refit → archived Z feature replay → frozen CE commitment → scoped supervision → matched detector fits → sealed E exports → scoring. The [CE chapter](experiments/06-current-count-error.md) records the exact feature definitions, spatial rules and train/holdout design. The [evaluation guide](evaluation.md) defines the scorer and paired analysis. The public files are projections of cohort aggregates. The original scoped execution packages, private inputs and exact replay code remain in the project archive.

| Public table | What you can check |
| --- | --- |
| [CE melanoma scores](../results/ce-scores.csv) | Nine model rows and four arithmetic means with checkpoint identifiers and their source fields. |
| [CE paired contrasts](../results/ce-contrasts.csv) | Per-seed and mean CE−Z/A/B/C differences, paired intervals and aggregated ROI consistency. |
| [CE frozen gates](../results/ce-gates.csv) | Original AP margins, per-seed safeguards and preserved source decisions. |
| [Source regression results](../results/ce-source-regression.csv) | Recorded pooled, specimen-equal and fold-range MAE from the grouped validation. |
| [Source ranking comparison](../results/ce-source-ranking.csv) | Error-unit capture at a common reviewed area, challenger contrasts and the random draw distribution summary. |
| [Provenance map](../results/provenance.json) | SHA-256 for source validation, label-free compatibility, commitment, release, failures, recovery, prediction coverage and final scoring. |

The final scoring receipt is `c3bfbbcab5c13fb42150686d45211fc3a40330fd02982def42ba42ebab704d09`. The source aggregate for the new melanoma tables is identified by `d586450de2ca37c0d9cafa6598e16312c2159e59cf80f9fb10681e63f7d507a1`. A digest identifies an owner-held artifact. Independent scientific reruns need the authorized study inputs, matching software and frozen implementation in addition to this documentation.

## Compute

The MacBook Air M4 study host had 16 GiB unified memory. The later frozen environment used macOS 15.5, Python 3.13.12, PyTorch 2.11.0, Torchvision 0.26.0 and the MPS backend. V3.2 used CPU FP32 for the loss computation after a runtime recovery, with the model running on MPS. Validate versions for each original experiment if attempting a separately authorized replication.

![Measured training times grouped by logged steps versus process intervals](../images/training-duration.svg)

- **Logged steps** sums time from optimizer-update records. Setup, calibration and checkpoint overhead can be outside the sum.
- **Process or cumulative time** uses the measured wall or recorded charged interval. The full V2.8 history includes multiple stages and calibrations. Cumulative V2.8 logs overlap in their earlier updates.
- **Estimates** are explicitly tagged in [training-times.csv](../results/training-times.csv). A blank duration marked MISSING means the archived timing is unavailable. NOT_APPLICABLE identifies assessments without a new model fit. The table also distinguishes a single branch from a shared series.

![Optimizer update counts for selected runs including the 15,200-update V2.8 history](../images/training-updates.svg)

![Observed peak MPS driver allocation for selected archival runs](../images/memory.svg)

The CE auxiliary source fit completed 5,670 updates in **5 h 57 m 16 s** of recorded fit wall time. The five later CE/control fits totaled **4 h 31 m 14 s** of accepted optimizer updates. B43 includes its 50 committed updates and the verified continuation from update 51. The training table preserves both the prospective estimate and the measured optimizer times. The CE run used the pinned environment above, with NumPy 2.2.6 and Pillow 10.4.0. [Training and recovery details](experiments/06-current-count-error.md#3-training-deviations-and-final-scoring).

Driver allocation measures a GPU-side component and does not include total process memory. The full V2.8 audit separately reported peak process RSS about 1.39 GiB. See [resource observations](../results/resources.csv).

![Measured source and target loss traces summarized in 25-update windows](../images/training-loss.svg)

The source/target loss plot uses the logged classification-plus-regression losses. A has no target branch. Grouping uses a median over every 25 updates and uses the raw logged component sums. Target-loss 1.0 and 0.5 settings belong to different training objectives. Neither loss trace establishes a held-out improvement.
