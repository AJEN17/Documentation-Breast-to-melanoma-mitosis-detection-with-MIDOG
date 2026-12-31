# Results

[Overview](README.md) · [Experiment chapters](EXPERIMENTS.md) · [Scoring guide](docs/evaluation.md) · [Compute](docs/reproducibility.md#compute)

These are historical development results. Read each panel within its cohort and method. **Point AP** ranks detections using 7.5-µm matching. The operating metrics use the named strict score cutoff. The reported physical area is the denominator for false positives per mm². **Count MAE** averages absolute count errors per region of interest (ROI). **Bias** is predicted count minus reference count. A dash marks an unavailable measurement or an inapplicable denominator.

The [detector table](results/detectors.csv) keeps full precision and checkpoint identities. The [metric archive](results/aggregates.csv) includes acquisition outcomes, paired contrasts, uncertainty summaries and frozen gate fields. The [provenance map](results/provenance.json) ties those values to exact owner-held historical evidence by digest and field.

## Initial baselines

### Day 2 and Day 2B

Day 2 trained for 1,200 updates on 16 XR breast specimens. One row is the eight-ROI breast assessment and the other is the ten-ROI melanoma E development set. The Day 2B rows are **five-case calibration**, including the original checkpoint for comparison. They describe threshold selection, not held-out performance.

| Version / arm | Seed | Scored checkpoint | Cutoff > | Point AP | F1 | Precision | Recall | TP / FP / FN | FP/mm² | Count MAE | Bias |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Day2 · breast assessment | 42 | update 1200 | 0.125 | — | 0.327 | 0.236 | 0.531 | 17 / 55 / 15 | — | 5.00 | 5.00 |
| Day2 · melanoma E | 42 | update 1200 | 0.125 | — | 0.161 | 0.163 | 0.160 | 26 / 134 / 136 | — | 12.40 | -0.20 |

| Version / arm | Seed | Scored checkpoint | Cutoff > | Point AP | F1 | Precision | Recall | TP / FP / FN | FP/mm² | Count MAE | Bias |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Day2B · XR calibration checkpoint | 42 | update 1200 | 0.125 | — | 0.180 | 0.131 | 0.289 | 11 / 73 / 27 | — | 10.00 | 9.20 |
| Day2B · XR calibration checkpoint | 42 | update 1600 | 0.125 | — | 0.133 | 0.115 | 0.158 | 6 / 46 / 32 | — | 6.40 | 2.80 |
| Day2B · XR calibration checkpoint | 42 | update 2000 | 0.8 | — | 0.000 | — | 0.000 | 0 / 0 / 38 | — | 7.60 | -7.60 |

The source-only continuation added 800 updates from weights alone. The historical transfer baseline remained at update 1,200. See [chapter 1](docs/experiments/01-initial-baselines.md).

### V2.1 and V2.2 breast cross-validation

Thirty held-out XR breast ROIs across five folds. Point AP is the **mean of five fold APs** in the summary. F1 and the detection counts are pooled from operating predictions. Each fold used its own source-calibrated threshold. The Run 1 archive also preserves pooled AP as a different quantity.

| Version / arm | Seed | Scored checkpoint | Cutoff > | Point AP | F1 | Precision | Recall | TP / FP / FN | FP/mm² | Count MAE | Bias |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V2.1 · XR-only | 42–46 | five selected fold checkpoints | fold-specific | 0.521 | 0.517 | 0.500 | 0.535 | 99 / 99 / 86 | — | 3.23 | 0.43 |
| V2.2 · Scanner-expanded | 42–46 | five selected fold checkpoints | fold-specific | 0.698 | 0.623 | 0.570 | 0.686 | 127 / 96 / 58 | — | 2.47 | 1.27 |

<details>
<summary>All ten held-out fold results</summary>

| Version / arm | Seed | Scored checkpoint | Cutoff > | Point AP | F1 | Precision | Recall | TP / FP / FN | FP/mm² | Count MAE | Bias |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V2.1 · V2.1 fold 0 | 42 | update 1440 | 0.4 | 0.486 | 0.472 | 0.404 | 0.568 | 21 / 31 / 16 | — | 4.83 | 2.50 |
| V2.1 · V2.1 fold 1 | 43 | update 2160 | 0.3 | 0.582 | 0.538 | 0.446 | 0.676 | 25 / 31 / 12 | — | 3.17 | 3.17 |
| V2.1 · V2.1 fold 2 | 44 | update 2880 | 0.175 | 0.397 | 0.419 | 0.520 | 0.351 | 13 / 12 / 24 | — | 3.67 | -2.00 |
| V2.1 · V2.1 fold 3 | 45 | update 1440 | 0.3 | 0.486 | 0.528 | 0.543 | 0.514 | 19 / 16 / 18 | — | 3.33 | -0.33 |
| V2.1 · V2.1 fold 4 | 46 | update 2160 | 0.25 | 0.656 | 0.627 | 0.700 | 0.568 | 21 / 9 / 16 | — | 1.17 | -1.17 |
| V2.2 · V2.2 fold 0 | 42 | update 6480 | 0.15 | 0.658 | 0.558 | 0.433 | 0.784 | 29 / 38 / 8 | — | 5.00 | 5.00 |
| V2.2 · V2.2 fold 1 | 43 | update 4320 | 0.3 | 0.789 | 0.693 | 0.684 | 0.703 | 26 / 12 / 11 | — | 0.50 | 0.17 |
| V2.2 · V2.2 fold 2 | 44 | update 6480 | 0.1 | 0.585 | 0.517 | 0.714 | 0.405 | 15 / 6 / 22 | — | 3.00 | -2.67 |
| V2.2 · V2.2 fold 3 | 45 | update 2160 | 0.2 | 0.592 | 0.539 | 0.462 | 0.649 | 24 / 28 / 13 | — | 2.50 | 2.50 |
| V2.2 · V2.2 fold 4 | 46 | update 4320 | 0.175 | 0.865 | 0.805 | 0.733 | 0.892 | 33 / 12 / 4 | — | 1.33 | 1.33 |

</details>


![Cross-validation plots of five fold point AP and count MAE values before and after scanner expansion](images/source-cross-validation.svg)

Expansion used more training specimens, additional scanner groups and more updates. The improvement belongs to the combined training recipe.

## Region selection and error capture

### Day 3 and V2.3A/B

Day 3 is an earlier six-specimen breast leave-one-out exercise with a separate exploratory E check. C is captured absolute regional count discrepancy. Each baseline kept the region budget fixed within its own experiment.

| Day 3 cohort | Learned capture | Density capture | Mean random capture | Available C |
| --- | --- | --- | --- | --- |
| Breast LOSO | 61 | 61 | 17.45 | 86 |
| Melanoma E | 134 | 133 | 52.21 | 262 |

V2.3A/B used the 30 XR breast OOF regions and selected 990 nonoverlapping cells under the primary area-matched protocol. Archived full-cell sensitivity results are in the metric table. The count oracle is label-aware and useful as an upper bound.

| Policy | C captured | Localization error units | False positives captured | False negatives captured | Available count error % |
| --- | --- | --- | --- | --- | --- |
| Operating density | 113.00 | 114.00 | 96.00 | 18.00 | 73.38 |
| Diagnostic density | 87.00 | 88.00 | 56.00 | 32.00 | 56.49 |
| Uncertainty | 104.00 | 106.00 | 74.00 | 32.00 | 67.53 |
| Random mean | 30.16 | 30.21 | 18.81 | 11.40 | 19.58 |
| Count oracle | 154.00 | 152.00 | 95.00 | 57.00 | 100.00 |
| Count-error Ridge | 122.00 | 123.00 | 96.00 | 27.00 | 79.22 |
| Localization Ridge | 124.00 | 125.00 | 96.00 | 29.00 | 80.52 |

![Equal-area count-error capture by density, uncertainty, random, Ridge and oracle policies](images/region-error-capture.svg)

The primary Ridge policy captured 122 rather than 113 error units under operating density. It improved 8 of 28 error-bearing specimens, below the predeclared 14. The decision was **NO-GO**. Some selector holdouts had been seen by an upstream prediction generator in the historical cross-fitting arrangement. Higher capture never established a downstream detector gain. See [chapter 2](docs/experiments/02-region-selection.md).

## Reference detector on breast

Six previously explored breast XR assessment ROIs. V2.2 used strict >0.150 and V2.8 Z used >0.575. The AP values use confidence ranking, while the operating statistics reflect their separate cutoffs.

| Version / arm | Seed | Scored checkpoint | Cutoff > | Point AP | F1 | Precision | Recall | TP / FP / FN | FP/mm² | Count MAE | Bias |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V2.2 · Archived V2.2 Fold 0 | 42 | Fold 0 update 6480 | 0.150 | 0.658 | 0.558 | 0.433 | 0.784 | 29 / 38 / 8 | 3.151 | 5.00 | 5.00 |
| V2.8D · Selected Z | 42 | epoch 90/update 6840 | 0.575 | 0.826 | 0.721 | 0.633 | 0.838 | 31 / 18 / 6 | 1.493 | 2.67 | 2.00 |

![Breast assessment bars for ranked AP, operating F1, and count MAE](images/source-assessment.svg)

The selected **Z** checkpoint was at epoch 90/update 6,840. The complete source run reached epoch 200/update 15,200 and took **15 h 35 min** as recorded. The six-case breast AP and any melanoma E AP describe different populations. See [chapter 3](docs/experiments/03-improved-detector.md).

## Melanoma E development results

### V2.4 and V2.5 · strict >0.150

All five rows use the ten melanoma E development ROIs. V2.4 reapplied the V2.2 Fold 0 checkpoint without target adaptation. V2.5 used equal optimizer counts and a paired source slot. Its random arm replaced one source crop with one target crop.

| Version / arm | Seed | Scored checkpoint | Cutoff > | Point AP | F1 | Precision | Recall | TP / FP / FN | FP/mm² | Count MAE | Bias |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V2.4B · v24 | 42 | V2.2 fold 0/update 6480 | 0.150 | 0.529 | 0.489 | 0.433 | 0.562 | 91 / 119 / 71 | 5.931 | 5.80 | 4.80 |
| V2.5 · 42-continued_source | 42 | terminal update 1000 | 0.150 | 0.556 | 0.328 | 0.210 | 0.747 | 121 / 455 / 41 | 22.677 | 41.40 | 41.40 |
| V2.5 · 42-random_adaptation | 42 | terminal update 1000 | 0.150 | 0.552 | 0.406 | 0.298 | 0.636 | 103 / 243 / 59 | 12.111 | 18.40 | 18.40 |
| V2.5 · 43-continued_source | 43 | terminal update 1000 | 0.150 | 0.594 | 0.504 | 0.412 | 0.648 | 105 / 150 / 57 | 7.476 | 9.70 | 9.30 |
| V2.5 · 43-random_adaptation | 43 | terminal update 1000 | 0.150 | 0.550 | 0.536 | 0.497 | 0.580 | 94 / 95 / 68 | 4.735 | 5.50 | 2.70 |

![Early melanoma transfer and paired source-only versus random adaptation outcomes](images/early-transfer.svg)

The area and FP/mm² values use the V2.6B replay at the same operating cutoff. The replay exactly reproduced the archived detection anchors. At the separate diagnostic floor of >0.05, V2.4 covered 150 of 162 references with 4,576 unmatched detections, or 228.070 per mm². Its predeclared verdict was **INCONCLUSIVE**. V2.5 completed and failed its frozen advancement screen. Its mean paired F1 gain coexisted with lower AP in each seed. Large changes in counting depended on the comparison arm.

### V2.6 and V2.6B · forensic and retrospective diagnostics

The 55-point E sweep kept V2.2 and all four V2.5 ranked candidate sets fixed. Each model could meet the historical frozen baseline F1 and count MAE somewhere on the retrospective grid. This is evidence about operating decisions on exposed E and does not establish a prospective cutoff. See the [275 archived grid rows](results/operating-sweep.csv).

![F1 curves across retrospective confidence thresholds with the original cutoff marked](images/threshold-sweep.svg)

### V2.9G and V2.9H · strict >0.575

Z and all five continued detector rows share E, the V2.8 starting point, seed 42 for continuation, and the same source crop stream. G used target-loss coefficient 1.0. H changed the coefficient to 0.5 on unchanged region selections. Each adaptation policy used 348 reviewed cells, 4.691795925266 mm² per arm. B and C shared 73 cells.

| Version / arm | Seed | Scored checkpoint | Cutoff > | Point AP | F1 | Precision | Recall | TP / FP / FN | FP/mm² | Count MAE | Bias |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V2.9G · Z | 42 | epoch 90/update 6840 | 0.575 | 0.694 | 0.651 | 0.705 | 0.605 | 98 / 41 / 64 | 2.043 | 2.50 | -2.30 |
| V2.9G · A | 42 | terminal update 500 | 0.575 | 0.750 | 0.694 | 0.657 | 0.735 | 119 / 62 / 43 | 3.090 | 3.90 | 1.90 |
| V2.9G · B | 42 | terminal update 500 | 0.575 | 0.734 | 0.649 | 0.866 | 0.519 | 84 / 13 / 78 | 0.648 | 6.50 | -6.50 |
| V2.9G · C | 42 | terminal update 500 | 0.575 | 0.710 | 0.653 | 0.736 | 0.586 | 95 / 34 / 67 | 1.695 | 4.50 | -3.30 |
| V2.9H · B_half | 42 | terminal update 500 | 0.575 | 0.588 | 0.485 | 0.753 | 0.358 | 58 / 19 / 104 | 0.947 | 9.90 | -8.50 |
| V2.9H · C_half | 42 | terminal update 500 | 0.575 | 0.716 | 0.657 | 0.748 | 0.586 | 95 / 32 / 67 | 1.595 | 4.10 | -3.50 |

![G and H precision, recall, and false-positive density at the fixed cutoff](images/pilot-operating.svg)

![Signed count bias for the frozen detector, source continuation, and target-adapted arms](images/pilot-bias.svg)

C−B AP was **−0.023895** against a required +0.030. The false-positive density increase also missed its safeguard. A had the highest G ranking, with count MAE 3.90 versus 2.50 for Z. H passed its narrower C-half versus B-half screen, but the gain was driven primarily by deterioration in B-half. C-half stayed below A. V2.9I proposed a seed-43 replication and lacks a completed result. See [chapter 4](docs/experiments/04-domain-adaptation.md).

## Later investigations

### V3.0 spatial disagreement count audit

Archived Z and A predictions on E complete-cell support. Each audit policy uses the same reviewed area. Raw Z is the unaudited comparison on the same complete-cell support. The original whole-ROI Z MAE is a different statistic.

| Policy | Exact MSE | Exact RMSE | Simulated MAE | Analytic bias |
| --- | --- | --- | --- | --- |
| Raw Z | 11.20 | 3.35 | 2.40 | -2.00 |
| Count disagreement | 26.59 | 5.16 | 3.24 | 0.00 |
| Density | 30.27 | 5.50 | 3.68 | 0.00 |
| Score uncertainty | 34.54 | 5.88 | 3.98 | 0.00 |
| Spatial disagreement | 27.33 | 5.23 | 3.35 | 0.00 |
| Uniform residual | 34.39 | 5.86 | 3.96 | 0.00 |
| Uniform direct | 65.54 | 8.10 | 5.79 | 0.00 |

![Count-audit mean squared error including the unreviewed raw Z comparator](images/spatial-audit.svg)

Each strategy reviewed 3.906 mm² of the 18.858 mm² complete-cell area. Spatial disagreement had 2.77% higher MSE than count disagreement, the strongest audited comparator. V3.0 **failed advancement**.

### V3.1 fixed-proposal verifier · seeds 42 and 43

All arms use the same frozen proposals on E. They change confidence ordering while retaining locations. The final scorer reproduced archived Z exactly. Z’s AP 0.694178 and count MAE 2.50 are in the G/H table above. The same Z cutoff was applied as a fixed diagnostic to the verifier scores.

| Version / arm | Seed | Scored checkpoint | Cutoff > | Point AP | F1 | Precision | Recall | TP / FP / FN | FP/mm² | Count MAE | Bias |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V3.1 · uniform 42 | 42 | verifier terminal update 500 on fixed Z proposals | 0.575 | 0.655 | 0.187 | 0.105 | 0.877 | 142 / 1211 / 20 | 60.357 | 119.10 | 119.10 |
| V3.1 · hard 42 | 42 | verifier terminal update 500 on fixed Z proposals | 0.575 | 0.619 | 0.588 | 0.595 | 0.580 | 94 / 64 / 68 | 3.190 | 6.00 | -0.40 |
| V3.1 · uniform 43 | 43 | verifier terminal update 500 on fixed Z proposals | 0.575 | 0.528 | 0.345 | 0.226 | 0.728 | 118 / 405 / 44 | 20.185 | 38.10 | 36.10 |
| V3.1 · hard 43 | 43 | verifier terminal update 500 on fixed Z proposals | 0.575 | 0.604 | 0.561 | 0.543 | 0.580 | 94 / 79 / 68 | 3.937 | 8.10 | 1.10 |

![Hard versus uniform negative sampling on the exact same proposal support, separated by seed](images/verifier-seeds.svg)

Hard−uniform AP decreased in seed 42 and increased in 43. The +0.019757 mean missed its +0.020 gate and the hard models remained below Z. **All five frozen criteria failed.** The original runtime and replay failures are engineering outcomes recorded separately from the final scientific result.

### V3.2 full-detector background-loss correction · seeds 42 and 43

Each branch used 500 updates. Compare corrected background against legacy *within each seed*. Frozen Z was replayed on E and breast. Its corresponding values are in the G/H and breast assessment tables. The matched successful runtime used CPU FP32 loss computation with MPS for the other model operations.

#### Melanoma E, ten development ROIs

| Version / arm | Seed | Scored checkpoint | Cutoff > | Point AP | F1 | Precision | Recall | TP / FP / FN | FP/mm² | Count MAE | Bias |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V3.2 · legacy 42 E | 42 | terminal update 500 | 0.575 | 0.741 | 0.677 | 0.681 | 0.673 | 109 / 51 / 53 | 2.542 | 2.80 | -0.20 |
| V3.2 · background 42 E | 42 | terminal update 500 | 0.575 | 0.743 | 0.697 | 0.685 | 0.710 | 115 / 53 / 47 | 2.642 | 3.00 | 0.60 |
| V3.2 · legacy 43 E | 43 | terminal update 500 | 0.575 | 0.710 | 0.650 | 0.665 | 0.636 | 103 / 52 / 59 | 2.592 | 2.50 | -0.70 |
| V3.2 · background 43 E | 43 | terminal update 500 | 0.575 | 0.641 | 0.606 | 0.564 | 0.654 | 106 / 82 / 56 | 4.087 | 7.60 | 2.60 |

![Background-loss correction and matched legacy full-detector continuation on E by seed](images/background-melanoma.svg)

#### Breast, six previously examined assessment ROIs

| Version / arm | Seed | Scored checkpoint | Cutoff > | Point AP | F1 | Precision | Recall | TP / FP / FN | FP/mm² | Count MAE | Bias |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V3.2 · legacy 42 breast | 42 | terminal update 500 | 0.575 | 0.883 | 0.687 | 0.548 | 0.919 | 34 / 28 / 3 | 2.322 | 4.17 | 4.17 |
| V3.2 · background 42 breast | 42 | terminal update 500 | 0.575 | 0.890 | 0.720 | 0.571 | 0.973 | 36 / 27 / 1 | 2.239 | 4.33 | 4.33 |
| V3.2 · legacy 43 breast | 43 | terminal update 500 | 0.575 | 0.812 | 0.717 | 0.600 | 0.892 | 33 / 22 / 4 | 1.824 | 3.00 | 3.00 |
| V3.2 · background 43 breast | 43 | terminal update 500 | 0.575 | 0.839 | 0.569 | 0.418 | 0.892 | 33 / 46 / 4 | 3.814 | 7.00 | 7.00 |

![Breast assessment for the same V3.2 branches as a source-retention check](images/background-breast.svg)

The mean corrected-minus-legacy E AP change was **−0.033064**. Correction gained roughly 0.002 in seed 42 and lost about 0.068 in seed 43. Every AP gate, the FP-density guard, and the count-MAE guard failed. The recall and breast retention guards passed. **Overall advancement failed.** See [chapter 5](docs/experiments/05-later-investigations.md).

### A1 and the P support gate

A1 examined optimizer differences on invented fixtures. The measured difference between pairing mechanisms was about **2.589% of the ordinary update norm** for fresh Adam and **0.059%** after three ordinary synthetic steps. The probe qualified a numerical mechanism on those fixtures. A real compiler, census and detector experiment remained deferred.

| P evidence gate quantity | Observed | Required minimum |
| --- | --- | --- |
| Usable positives | 21 | 24 |
| Usable hard backgrounds | 4 | 24 |
| Promotable positive proxies | 0 | 12 |
| Specimens with both error classes | 0 | 4 |

**Insufficient support.** This support screen applied to a specific melanoma-trained fixed-candidate reranker. It does not establish how full-detector adaptation with a different supervision scheme behaves.

## V2.9G-CE status

**Complete. Technical scoring PASS. Scientific advancement FAIL.** The final evaluation scored nine models on the same ten melanoma E development specimens. The scoring operation first reproduced archived Z, A42, B42 and C42 scores exactly. Source Gate B remains PASS and source Gate C remains FAIL.

[Detailed experiment chapter](docs/experiments/06-current-count-error.md) · [Code behind these results](code/README.md#find-the-code-for-a-result) · [Train the detector](code/TRAINING.md) · [Full-precision score CSV](results/ce-scores.csv) · [Paired contrasts CSV](results/ce-contrasts.csv) · [Frozen gates CSV](results/ce-gates.csv)

### Final melanoma E scores

Z is the frozen V2.8 checkpoint. A continues breast training. B, C and CE use equal-area random, density and count-error-guided selections, respectively. The digits on each model name give its training seed. All continuation checkpoints are from update 500. AP uses ranked point detections matched one-to-one within 7.5 µm. Operating scores use strict **>0.575**. Count MAE and signed bias are in mitoses per ROI. Negative bias means undercounting. The mean rows average the two seed metrics with equal weight, including the counts.

| Model | Point AP | Precision | Recall | F1 | TP | FP | FN | Count MAE | Signed bias | FP/mm² |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Z | 0.6942 | 0.7050 | 0.6049 | 0.6512 | 98 | 41 | 64 | 2.50 | −2.30 | 2.0435 |
| A42 | 0.7505 | 0.6575 | 0.7346 | 0.6939 | 119 | 62 | 43 | 3.90 | +1.90 | 3.0901 |
| B42 | 0.7336 | 0.8660 | 0.5185 | 0.6486 | 84 | 13 | 78 | 6.50 | −6.50 | 0.6479 |
| C42 | 0.7097 | 0.7364 | 0.5864 | 0.6529 | 95 | 34 | 67 | 4.50 | −3.30 | 1.6946 |
| CE42 | 0.7215 | 0.7034 | 0.6296 | 0.6645 | 102 | 43 | 60 | 3.50 | −1.70 | 2.1431 |
| A43 | 0.6935 | 0.6750 | 0.6667 | 0.6708 | 108 | 52 | 54 | 2.80 | −0.20 | 2.5917 |
| B43 | 0.6856 | 0.7059 | 0.5926 | 0.6443 | 96 | 40 | 66 | 4.00 | −2.60 | 1.9936 |
| C43 | 0.6671 | 0.6387 | 0.6111 | 0.6246 | 99 | 56 | 63 | 3.50 | −0.70 | 2.7911 |
| CE43 | 0.7022 | 0.6516 | 0.6235 | 0.6372 | 101 | 54 | 61 | 3.70 | −0.70 | 2.6914 |
| A mean | 0.7220 | 0.6662 | 0.7006 | 0.6823 | 113.5 | 57 | 48.5 | 3.35 | +0.85 | 2.8409 |
| B mean | 0.7096 | 0.7859 | 0.5556 | 0.6465 | 90 | 26.5 | 72 | 5.25 | −4.55 | 1.3208 |
| C mean | 0.6884 | 0.6876 | 0.5988 | 0.6388 | 97 | 45 | 65 | 4.00 | −2.00 | 2.2428 |
| CE mean | 0.7118 | 0.6775 | 0.6265 | 0.6509 | 101.5 | 48.5 | 60.5 | 3.60 | −1.20 | 2.4173 |

### What changed relative to each control

The values below are two-seed mean differences, CE minus the comparator. For count MAE, a negative difference is better. Intervals use 2,000 paired whole-ROI draws with common indices across models and seeds.

| Comparator | Δ AP [95% interval] | Δ F1 [95% interval] | Δ count MAE [95% interval] | Δ signed bias |
| --- | ---: | ---: | ---: | ---: |
| Z | +0.0177 [−0.0576, +0.0996] | −0.0003 [−0.0518, +0.0662] | +1.10 [−0.80, +3.00] | +1.10 |
| A | −0.0101 [−0.0691, +0.0461] | −0.0315 [−0.0874, +0.0274] | +0.25 [−1.50, +2.25] | −2.05 |
| B | +0.0023 [−0.0457, +0.0547] | +0.0044 [−0.0187, +0.0402] | −1.65 [−3.75, +0.20] | +3.35 |
| C | +0.0235 [+0.0116, +0.0391] | +0.0121 [−0.0110, +0.0375] | −0.40 [−1.30, +0.45] | +0.80 |

![Paired CE AP and count-MAE differences versus Z, A, B and C, with specimen bootstrap intervals](images/ce-melanoma-effects.svg)

- **Density C.** CE improved AP by +0.0118 in seed 42 and +0.0351 in seed 43. The mean gain was **+0.0235 [95% interval +0.0116, +0.0391]**, below the +0.030 advancement margin. CE improved AP on eight of nine ROIs with defined AP in the two-seed summary, with one tie. F1 improved in both seeds. Mean recall rose by 2.78 percentage points and precision fell by 1.00 point. Count MAE improved by 1.00 in seed 42 and worsened by 0.20 in seed 43. Mean undercounting declined from −2.00 to −1.20. This comparison used two fixed footprints differing by 73 regions.
- **Random B.** CE reduced count MAE in both seeds (−3.00 and −0.30), a 31.4% mean reduction. Mean recall rose by 7.10 percentage points, precision fell by 10.84 points, and FP density rose by 1.10/mm². The AP and F1 directions varied by seed. The FP-density safeguard failed in seed 42.
- **Source-only A.** CE had lower mean AP and F1, lower recall in both seeds and 0.25 higher mean count MAE. The AP direction varied by seed.
- **Frozen Z.** CE improved AP in both seeds and had nearly identical mean F1. Mean count MAE was 44% higher. Mean bias moved closer to zero (−2.30 to −1.20), while mean precision fell and mean FP density rose.

The [paired contrasts CSV](results/ce-contrasts.csv) gives all ten metrics for each seed and the two-seed summaries, with absolute and relative changes, interval limits and better/tied/worse/undefined ROI counts. The interval against C excludes zero and contains the +0.030 margin. It supports a positive contrast on E, while the observed mean gain failed the margin. The experiment used two seeds and one acquisition footprint per policy. E is development-exposed, and patient and parent-slide grouping is unresolved.

### Original scientific advancement rules

All three prespecified mean AP gains failed.

| Comparator | Mean CE AP gain | Required gain | Decision |
| --- | ---: | ---: | ---: |
| A | −0.0101 | +0.020 | FAIL |
| B | +0.0023 | +0.030 | FAIL |
| C | +0.0235 | +0.030 | FAIL |

The following were required in each seed. Each cell gives the decision and the measured difference.

| Comparator | Seed | AP > 0 | FP/mm² increase ≤ 1.00 | Count MAE increase ≤ 0.50 | Recall change ≥ −0.03 |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 42 | FAIL (−0.0290) | PASS (−0.9470) | PASS (−0.4000) | FAIL (−0.1049) |
| A | 43 | PASS (+0.0087) | PASS (+0.0997) | FAIL (+0.9000) | FAIL (−0.0432) |
| B | 42 | FAIL (−0.0121) | FAIL (+1.4952) | PASS (−3.0000) | PASS (+0.1111) |
| B | 43 | PASS (+0.0166) | PASS (+0.6978) | PASS (−0.3000) | PASS (+0.0309) |
| C | 42 | PASS (+0.0118) | PASS (+0.4486) | PASS (−1.0000) | PASS (+0.0432) |
| C | 43 | PASS (+0.0351) | PASS (−0.0997) | PASS (+0.2000) | PASS (+0.0123) |

Z served as a descriptive baseline. Technical scoring PASS and the positive AP contrast versus C leave the overall **scientific advancement FAIL** decision intact. Direct melanoma regional error capture and predictive transfer remain unverified. No independent external validation was performed.

### Breast source results

These comparisons concern regional count-error capture on **18 breast holdouts**, with the same 484-cell review budget per policy. The matched melanoma adaptation experiment has its own endpoints.

| Source ranking policy | Error units captured out of 174 | Capture share |
| --- | ---: | ---: |
| Frozen Ridge | 110 | 63.22% |
| Logistic | 105 | 60.34% |
| Pairwise | 104 | 59.77% |
| Rank fusion | 102 | 58.62% |
| Retained-score density | 96 | 55.17% |
| Operating-count density | 68 | 39.08% |
| Random selection mean | 37.151 | 21.35% |
| Label-aware oracle | 169 | 97.13% |

The label-aware oracle used the source references. Repeated random selection averaged 1,000 draws. Ridge captured more error units than the density rules, while its specimen-equal numerical regression MAE was **0.128271** versus **0.081117** for always predicting zero and **0.142556** for the operating-density Ridge regressor. Source Gate B passed for variation and support. Source Gate C failed on the regression requirement. [Source validation methods and results](docs/experiments/06-current-count-error.md#1-breast-training-and-selector-validation)

### Auxiliary fit measurements

The seed-42 auxiliary detector completed 5,670 updates on 84 breast specimens, with 18 other breast specimens reserved for later source validation. Fit wall time was **5 h 57 m 16 s**.

| Training-log measure | First 100 updates | Last 100 updates |
| --- | ---: | ---: |
| Mean classification loss | 0.75301 | 0.10368 |
| Mean box regression loss | 0.16755 | 0.04898 |
| Mean logged seconds per update | 3.85 | 3.71 |

![Classification and box regression loss over the auxiliary source fit](images/ce-training-loss.svg)

Peak recorded process RSS was 0.895 GiB. Later fixed scoring on the 18 held-out breast specimens measured AP **0.804783** and F1 **0.715134**. [Auxiliary holdout and selector details](docs/experiments/06-current-count-error.md#1-breast-training-and-selector-validation)

[Compute and timing evidence](docs/reproducibility.md#compute) · [Original experiment chapters](EXPERIMENTS.md)
