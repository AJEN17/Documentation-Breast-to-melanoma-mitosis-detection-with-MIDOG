# 3. Improved detector

[Experiment index](../../EXPERIMENTS.md) · [Breast results](../../RESULTS.md#reference-detector-on-breast)

## V2.7 design and V2.8 implementation

V2.7 set out the reference-detector development plan. V2.8 implemented a reference-aligned RetinaNet with a ResNet-18 encoder, feature pyramid, and two output paths for detection scores and box positions. Unlike the early ResNet-50 model, V2.8 followed a microscopy-specific recipe with training-only RGB statistics, native 512-pixel tiles, and fixed source calibration for checkpoint choice.

![RetinaNet schematic from native tile through multi-scale features, scored boxes and merged candidates](../../images/retinanet.svg)

V2.8A addressed numerical and optimizer replay. V2.8B separated MPS and calibration timing, recovered TIFF orientation handling and supported the owner-run pilot. V2.8C completed the guarded continuation and verification. V2.8D added the paired six-ROI breast assessment and recovered its reference-scoring workflow. Synthetic tests and disposable hardware probes are separate from the scientific train and assessment.

## What was trained and what was selected

- 102 breast specimens supplied training. Five separate XR breast ROIs supplied calibration.
- The complete run consumed 15,200 updates through epoch 200 and roughly 15 h 35 min of cumulative measured time, including calibration. A rolling run and its terminal state are distinct from the selected model.
- **Z is epoch 90/update 6,840**, selected on the five source calibration ROIs. Its operating cutoff was strict >0.575. Calibration point AP at that checkpoint was 0.6357137092287602. The evaluation on the six historically explored assessment ROIs is separate.

| Version | Technique | Point AP | F1 | Count MAE | Training time | Outcome |
| --- | --- | --- | --- | --- | --- | --- |
| V2.2 | Archived V2.2 Fold 0 | 0.658 | 0.558 | 5.00 | Reused checkpoint | Paired assessment |
| V2.8D | Selected Z | 0.826 | 0.721 | 2.67 | 15 h 35 m full source run | Paired assessment |

![Paired breast assessment for the old Fold 0 checkpoint and selected V2.8 Z](../../images/source-assessment.svg)

On the same six breast XR assessment ROIs, recorded point AP was about 0.658 for V2.2 and 0.826 for Z. The threshold-dependent operating columns retain each model’s own archived cutoff. This source improvement supports a stronger starting point and does not measure melanoma generalization. See [measurement definitions](../evaluation.md) and [timing provenance](../../results/training-times.csv).
