# Evaluation guide

[Results](../RESULTS.md) · [Data roles](dataset.md) · [Limitations](limitations.md)

![Evaluation sequence showing training, sealed prediction export, scoped reference scoring and gate checks](../images/score-workflow.svg)

1. Freeze the checkpoint and export image-only predictions in native coordinates.
2. Convert points into physical distance using the source TIFF’s horizontal and vertical spacings. Each prediction can match at most one reference, and each reference at most one prediction. The frozen study matcher uses a radius of **7.5 µm**.
3. For **ranked point AP**, sort detections by confidence and summarize the precision–recall curve under the frozen ranking rule. Point AP and the compatible mAP50 diagnostic are separate fields. A change to a displayed operating cutoff does not change already computed ranked AP.
4. For **operating metrics**, keep predictions strictly above the named cutoff before one-to-one matching. Early Day 2 uses >0.125. V2.4 and V2.5 use >0.150 on E. The late Z-related panels use >0.575. Preserve branch-specific thresholds when evaluating breast assessments and fold-specific thresholds in cross-validation.
5. Compare the matched controls under the paired cohort and original advancement criteria. A threshold sweep on E is retrospective.

| Metric | Meaning |
| --- | --- |
| TP / FP / FN | Matched detections, unmatched predictions, and missed references. |
| Precision | TP divided by TP + FP, among predicted positives. |
| Recall | TP divided by TP + FN, among reference positives. |
| F1 | Harmonic mean of precision and recall at the named cutoff. Report the pooled definition used by the archived scorer. |
| FP/mm² | False positives divided by the corresponding physical evaluated area. Complete-cell and whole-ROI denominators differ. |
| Count MAE | Average of the absolute predicted-minus-reference count difference per ROI. FP and FN can cancel inside one region. |
| Signed count bias | Mean predicted-minus-reference count. Negative values indicate undercounting. |
| Count audit MSE | Mean squared counting error under the audit’s design. It has squared units and places more weight on large errors. |

Low-floor proposal coverage answers whether a reference had a detectable candidate somewhere in a permissive list. It can coexist with many false positives. Report it with the diagnostic candidate burden.

Intervals from paired ROI resampling condition on the included specimens and trained models. An ROI is not necessarily an independent patient. Repeated E evaluation, small panels and single acquisition draws limit the claims. See the [full column-level provenance](../results/provenance.json).
