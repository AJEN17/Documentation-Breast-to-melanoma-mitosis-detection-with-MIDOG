# How the methods work

[Overview](../README.md) · [Experiments](../EXPERIMENTS.md) · [Scoring](evaluation.md)

## Detector

RetinaNet looks for objects at several scales in each tile. A backbone extracts features, and the detection heads propose a position and assign a confidence score. The study moved from a ResNet-50 FPN v2 baseline to a reference-aligned ResNet-18 microscope detector. A candidate position is the center of a retained box. Overlapping tiles cover the ROI, and suppression merges duplicate detections. Check the experiment's own geometry and cutoff before comparing outputs.

![RetinaNet schematic showing native tiles, feature extraction, heads and duplicate suppression](../images/retinanet.svg)

## Transfer and annotation

Training on breast and measuring melanoma exposes a domain shift in tissue appearance and possibly scanner or stain properties. In V2.9G, each continuation started from frozen Z. A ran on breast crops only. Random B and confidence-density C kept the same breast crops and added reviewed melanoma crops. Only positions with permitted supervision contributed target background or positive losses. The area budget fixes the physical opportunity for review.

![Breast inputs shared across arms, selected melanoma crops added to B and C, and the same E evaluation](../images/domain-adaptation.svg)

## Region ranking

- **Random** provides a label-free baseline.
- **Density** in V2.9G sums post-suppression confidence scores strictly above 0.05 and divides by the cell’s physical area.
- **Uncertainty** prioritizes uncertain detections in the specific historical offline policy.
- **Predicted count error** estimates the magnitude of the count discrepancy from label-free detector features. Its training target is the absolute difference between the predicted and reference counts in a region.

The historical first-stage selectors and the prospective CE predictor are distinct recipes. The current CE plan uses source auxiliary holdout predictions and specimen-grouped Ridge validation. Acquiring more error-bearing regions and learning from those annotations are separate outcomes. [Acquisition chapter](experiments/02-region-selection.md) · [Current CE experiment](experiments/06-current-count-error.md)
