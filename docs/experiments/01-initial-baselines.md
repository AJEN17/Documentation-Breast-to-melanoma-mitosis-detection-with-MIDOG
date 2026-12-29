# 1. Initial baselines

[Experiment index](../../EXPERIMENTS.md) · [Complete results](../../RESULTS.md#initial-baselines)

## Legacy pilot and Day 1

The first work checked that tiled histology ROIs could be loaded with the right physical spacing, that overlapping tiles did not create duplicate detections, and that matching agreed with a reference matcher. Day 1 prepared separate source training, calibration, predictor-fit and assessment roles plus melanoma acquisition and development roles. These checks and the legacy checkpoint output are technical evidence.

## Day 2 and Day 2B

The first fresh detector was a single-class RetinaNet with ResNet-50 FPN v2 and RGB normalization. Day 2 used **16 XR breast training specimens**, seed 42 and 1,200 updates, with five separate source calibration ROIs. Training took **10 m 02 s**. At the source-calibrated strict >0.125 cutoff, the ten melanoma development ROIs produced **26 TP, 134 FP and 136 FN** with count MAE **12.40**. The early analysis did not record ranked AP for that result.

Day 2B restarted the optimizer from the stored weights and added 800 updates to reach 2,000. Its additional workload took **6 m 38 s**. The comparison at 1,200, 1,600 and 2,000 used the calibration cohort. The project retained the 1,200-update model as its early baseline. The earlier melanoma result is not a score for the 2,000-update model.

## V2, V2.1 and V2.2

**V2** was the proposal and diagnostic period. Numerical, batch, sampling and recovery smoke tests belong to technical readiness. **V2.1** trained five XR-only fold models for 2,880 updates per fold. **V2.2** added 39 S360 and 39 CS2 breast specimens to the fold training recipe and ran 8,640 updates per fold. The evaluation used the same thirty held-out XR breast ROIs over five folds. The folds used seeds 42 through 46 and evaluated separate selected checkpoints.

![Each XR holdout fold shown for V2.1 and the expanded V2.2 recipe](../../images/source-cross-validation.svg)

| Version | Technique | Point AP | F1 | Count MAE | Training time | Outcome |
| --- | --- | --- | --- | --- | --- | --- |
| V2.1 | XR-only | 0.521 | 0.517 | 3.23 | See time log | Completed CV |
| V2.2 | Scanner-expanded | 0.698 | 0.623 | 2.47 | See time log | Completed CV |

AP in this table is the mean across folds. Operating F1 pools detections using each fold's own cutoff. Mean AP improved after expansion. The protocol changed training volume, scanner coverage and update exposure together, so the evidence supports the combined training recipe. It does not isolate scanner diversity. Exact logged step sums, calibration overhead and available wall durations are in the [timing table](../../results/training-times.csv). See the exact [fold results](../../RESULTS.md#v21-and-v22-breast-cross-validation).
