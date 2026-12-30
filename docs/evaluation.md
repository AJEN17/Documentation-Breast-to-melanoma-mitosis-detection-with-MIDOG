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

For the completed CE experiment, the image-only export was sealed before reference scoring. The original Z/A42/B42/C42 scores replayed exactly, followed by the five new fits. The strict `>0.575` threshold was taken from the frozen Z protocol and used unchanged. FP/mm² uses the full scored ROI area. Two-seed means average the seed metrics.

The CE paired 95% intervals use 2,000 whole-ROI bootstrap draws with PCG64 seed 20261127 and common draws across models and seeds. The counts of undefined draws and better/tied/worse/undefined ROIs are retained in the aggregate contrast table. The intervals condition on these trained models and observed specimens. Repeated E evaluation, unresolved patient and parent-slide grouping, two optimizer seeds and one acquisition footprint per policy limit the claims. [Final results and thresholds](../RESULTS.md#v29g-ce-status) · [Aggregate contrasts](../results/ce-contrasts.csv) · [Provenance](../results/provenance.json).
