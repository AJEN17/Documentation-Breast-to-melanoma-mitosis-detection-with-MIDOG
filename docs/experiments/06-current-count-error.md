# 6. Current count-error experiment

[Experiment index](../../EXPERIMENTS.md) · [Status in Results](../../RESULTS.md#v29g-ce-status)

**Auxiliary breast fit and holdout export completed.** The frozen package’s verifier confirmed 18 image-only prediction files. The auxiliary fit completed its planned 5,670 updates, seed 42, with batch size 12, using 84 breast specimens and normalizing with those 84 alone. Recorded fit wall time was **5 h 57 m 16 s**. The frozen 12,600-update schedule horizon set learning-rate progress. The run stopped at the committed update 5,670.

The terminal checkpoint SHA-256 is `2b4f0ecea44f7c06dc1bbcff9b730bad08a58ea9dddc33c9a97bacb00cd3d7f3`. The verified export receipt SHA-256 is `8f5d94883a39ac02c51a8ed48a8969668eeb6e2d46956522f82820a8b104c7a0`. The [provenance map](../../results/provenance.json) also records the fit completion and training log digests.

![Six prospective CE steps across source fit, selector validation, P compatibility, committed selection, matched training and scoring](../../images/ce-workflow.svg)

## What CE changes

Instead of selecting regions by estimated mitosis density, CE ranks full 512-pixel acquisition cells by **predicted absolute count error**. The candidate method aims to find regions where the frozen detector’s count might be wrong. One false detection and one miss may cancel in a count. For that reason the score’s usefulness as an acquisition policy is separate from detector ranking after adaptation.

1. **Completed.** Train an auxiliary detector from the pinned public ResNet-18 initializer on the 84 breast specimens and export predictions on the 18 auxiliary holdouts.
2. After separate approval, join only the holdout labels, perform source-grouped validation and fit the frozen Ridge model. The 18 cases were outside the auxiliary fit but were used historically to train Z, so they cannot independently establish transfer to Z.
3. Check label-free feature compatibility against the archived Z candidates on melanoma P. Freeze the ranking and select equal-area regions before any permitted annotation release.
4. Train CE from Z and compare with source-only A, random B and density C at 500 updates per branch. The two-seed design conditionally reuses verified historical A/B/C42 and plans CE42 plus A/B/C/CE43.
5. Score a sealed E export with the frozen ranked point and operating metrics. E remains an exposed development evaluation.

## Advancement and boundaries

The amendment preserves failed source usefulness criteria. A technically sound weak predictor can be studied only under an explicit exploratory deployment decision. A pure tie ranking requires separate authorization and is interpreted as a coordinate-order control. Leakage, invalid geometry or unauthorized supervision stop the procedure.

The original budget was about seven Mac-hours for auxiliary fit and export. Stage 1 estimated about **4 h 32 m** of optimizer time for the five proposed downstream fits, excluding qualification, transfer checks, inference, scoring and approvals. The prospective continuation amendment preceded the real Stage 2 results and preserves the original Ridge usefulness criteria. The source-reference join, Ridge validation and all melanoma efficacy steps remain pending.
