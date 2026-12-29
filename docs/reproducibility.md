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

## Compute

The MacBook Air M4 study host had 16 GiB unified memory. The later frozen environment used macOS 15.5, Python 3.13.12, PyTorch 2.11.0, Torchvision 0.26.0 and the MPS backend. V3.2 used CPU FP32 for the loss computation after a runtime recovery, with the model running on MPS. Validate versions for each original experiment if attempting a separately authorized replication.

![Measured training times grouped by logged steps versus process intervals](../images/training-duration.svg)

- **Logged steps** sums time from optimizer-update records. Setup, calibration and checkpoint overhead can be outside the sum.
- **Process or cumulative time** uses the measured wall or recorded charged interval. The full V2.8 history includes multiple stages and calibrations. Cumulative V2.8 logs overlap in their earlier updates.
- **Estimates** are explicitly tagged in [training-times.csv](../results/training-times.csv). A blank duration marked MISSING means the archived timing is unavailable. NOT_APPLICABLE identifies assessments without a new model fit. The table also distinguishes a single branch from a shared series.

![Optimizer update counts for selected runs including the 15,200-update V2.8 history](../images/training-updates.svg)

![Observed peak MPS driver allocation for selected archival runs](../images/memory.svg)

The CE auxiliary source fit completed 5,670 updates in 5 h 57 m 16 s of recorded fit wall time. The training table separately records its original estimate and the proposed downstream optimizer budget.

Driver allocation measures a GPU-side component and does not include total process memory. The full V2.8 audit separately reported peak process RSS about 1.39 GiB. See [resource observations](../results/resources.csv).

![Measured source and target loss traces summarized in 25-update windows](../images/training-loss.svg)

The source/target loss plot uses the logged classification-plus-regression losses. A has no target branch. Grouping uses a median over every 25 updates and uses the raw logged component sums. Target-loss 1.0 and 0.5 settings belong to different training objectives. Neither loss trace establishes a held-out improvement.
