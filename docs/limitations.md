# Limitations and negative results

[Results](../RESULTS.md) · [Experiment chapters](../EXPERIMENTS.md)

![Signed count bias for G/H models at the common historical E cutoff](../images/pilot-bias.svg)

## What constrains the conclusions

- **Repeated evaluation.** All published-candidate melanoma E metrics describe an exposed ten-ROI development cohort. Breast CV, breast calibration, breast assessment, E and official test roles stay separate.
- **Patient and slide grouping.** Case IDs do not guarantee unique or disjoint patients. The project does not have a verified grouping crosswalk. ROI intervals are conditional on the observed specimens and cannot serve as patient-level inference.
- **Shared acquisitions.** A second optimizer seed with the same acquisition selection does not sample a second acquisition draw.
- **Annotation cost.** Physical area is a controlled proxy. The historical records lack a time-on-task measurement for expert review. Released references also have possible annotation errors.
- **Threshold use.** Some arms inherit Z’s cutoff even after their score distributions change. Retrospective E cutoff sweeps are diagnostics and do not establish portable thresholds.
- **Available archives.** Some older checkpoint hashes, exact wall times and binary-only records are unavailable in this public candidate. A rounded duration and a missing duration remain distinct.

## Negative findings worth preserving

| Outcome | Supported interpretation |
| --- | --- |
| V2.3B Ridge failed its consistency gate | Pooled capture gains were concentrated across cases. |
| V2.5 adaptation failed its development screen | Mean paired F1 improved alongside worse ranked AP and failed safeguards. |
| V2.9G density failed | Equal-area density did not improve AP over random under the tested recipe. |
| V2.9H produced a mixed interaction | The half-weight density contrast was positive mainly because random worsened. The density arm stayed below source-only A. |
| V3.0, V3.1 and V3.2 failed advancement | Each intervention has its original paired comparison and gate. Failure of a tested configuration does not generalize to every future method. |
| A1 and P-only support gate stopped short of detector efficacy | A1 supplied synthetic feasibility evidence. The real P gate found insufficient support for one specific reranker. |
| V2.9I replication | The separate replication plan remains without a verified completed evaluation. The later V2.9G-CE experiment has its own matched seed-43 controls. |
| V2.9G-CE source regression | Source Gate C failed. Ridge captured more breast error units than the density baselines, and numerical MAE was higher than predicting zero. |
| V2.9G-CE downstream advancement | Technical scoring passed. CE improved AP versus density in both seeds, yet the mean difference missed the advancement margin. CE also missed its AP margins against random and source-only continuation. |

Neither the downstream comparisons nor the label-free compatibility check measured the relationship between predicted and reference-defined count errors on melanoma. Direct B/C/CE error capture, breast retention for the new CE fits, and independent external validation are untested. [CE questions and next proposed analysis](experiments/06-current-count-error.md#proposed-next-question)

The archive is research evidence about detection and counting under the tested protocols. It does not establish clinical utility.
