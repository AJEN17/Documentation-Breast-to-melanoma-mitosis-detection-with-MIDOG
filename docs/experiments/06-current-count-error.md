# 6. Completed count-error experiment

[Experiment index](../../EXPERIMENTS.md) · [Final melanoma scores and gates](../../RESULTS.md#v29g-ce-status) · [Evidence identifiers](../../results/provenance.json) · [Code behind this experiment](../../code/README.md)

**V2.9G-CE completed. Technical scoring passed. The scientific advancement gate failed.** The frozen count-error policy improved point AP over density selection in both training seeds. The mean gain was +0.0235, below the required +0.030. Its mean count error was lower than random and density selection and higher than ordinary breast-only continuation and frozen Z.

![Completed workflow from the breast holdout fit and frozen Ridge selector to matched melanoma training and final scoring](../../images/ce-workflow.svg)

## The question

Given the same area of melanoma tissue to review, does a detector learn more from regions where its **mitosis count is predicted to be wrong**? The idea was that these regions might contain examples that improve the detector. We started with V2.8 Z, a RetinaNet detector with a ResNet-18 encoder trained on 102 breast specimens. All continuation arms used the V2.9G framework.

| Arm | How it used melanoma tissue |
| --- | --- |
| Z | Frozen breast-trained baseline. |
| A | Continued training on breast tissue only. |
| B | Adapted using a fixed, uniform-random selection of melanoma regions. |
| C | Adapted using regions with the highest total retained confidence score per mm². |
| CE | Adapted using regions with the highest predicted absolute count error from frozen Ridge. |

Ranking regions by true error, estimating the amount of error, and improving the detector after annotation are three separate tests. A missed mitosis and an extra detection in the same region can cancel in the count even when both detections are wrong.

## 1. Breast training and selector validation

The auxiliary detector started from the public ResNet-18 initializer. It fit on **84 breast specimens**, with input normalization computed on those 84. It held out **18 other breast specimens**, six each from scanner groups XR, S360 and CS2. The seed-42 fit used batch size 12, 63 updates per epoch and the fixed terminal update **5,670** on a 12,600-update learning-rate schedule. The fit took **5 h 57 m 16 s** and peak recorded process memory was **0.895 GiB**. The image-only export verified all 18 files. These specimens were held out from the auxiliary detector. They were part of Z's original training set.

After the source reference join, the auxiliary holdout detector scored point AP **0.804783** with 7.5 µm matching. At strict `>0.575`, F1 was **0.715134**, precision **0.825342**, recall **0.630890**, TP/FP/FN **241/51/141**, FP density **1.411199/mm²**, count MAE **6.00** and signed bias **−5.00**. At the permissive `>0.05` candidate floor, 379/382 reference mitoses matched, alongside 5,857 unmatched detections. There was no frozen detector-accuracy gate for this auxiliary fit.

### How the frozen Ridge score works

Each complete native **512 × 512 pixel** cell owns points within its left/top-inclusive, right/bottom-exclusive bounds. Border fragments are excluded. Area in mm² is `512 × 512 × x_spacing_µm × y_spacing_µm / 1,000,000`. The count-error target is `abs(number of scores >0.575 − number of reference mitosis centers)` in that cell. The full detector candidate stream was already suppressed and retained scores strictly above 0.05.

| # | Feature | Definition |
| --- | --- | --- |
| 1 | Operating count | Number of retained detections with score strictly above 0.575. |
| 2 | Retained count | Number of detections in the retained stream. |
| 3 | Retained score-mass density | Sum of retained confidence scores divided by full cell area in mm². |
| 4 | Mean score | Arithmetic mean of retained scores. |
| 5 | Maximum score | Highest retained score. |
| 6 | Score spread | Population standard deviation of retained scores. |
| 7 | Lower quartile | 25th percentile of retained scores. |
| 8 | Upper quartile | 75th percentile of retained scores. |
| 9 | Near-cutoff count | Number of scores in the inclusive interval [0.525, 0.625]. |
| 10 | Nearest-neighbor distance | Mean across retained detections of the distance to their nearest retained neighbor in the cell. The two axis spacings give distance in µm. |
| 11 | Physical area | Full rectangular cell area in mm². |

Empty-cell score summaries are zero. Nearest-neighbor distance is zero with fewer than two candidates. Across the **18 leave-one-specimen-out folds**, each fit used the other 17 specimens. Each training specimen had total weight one. The fit used weighted means and population standard deviations estimated on its training fold, with scale one for a constant feature. Ridge had an unpenalized intercept and coefficient penalty **10**. Negative predictions were clipped to zero. Scores were ranked from highest to lowest, with ties resolved by ascending native x, then y. The fixed deployment predictor was refit on all 18 after validation.

### What passed and failed

There were 2,268 complete source cells. Of these, 2,100 had zero error and 168 held 174 error units across 16 specimens. **Source Gate B passed** the support and variation screen. The support screen required at least two error-bearing specimens and two distinct observed error values. Each policy had the same source budget of 484 cells (7.058169 mm²). Each specimen’s quota was one fifth of the native full-rectangle area in whole cells, capped by the number of complete cells. Ridge captured **110/174** error units, versus **96/174** for retained-score density and **68/174** for operating-count density. It won eight of 16 error-bearing specimens against retained-score density, tied seven and lost one.

| Source numerical regression | Pooled MAE | Specimen-equal MAE |
| --- | ---: | ---: |
| Frozen Ridge | 0.122941 | 0.128271 |
| Constant zero | 0.076720 | 0.081117 |
| Operating-density Ridge | 0.138529 | 0.142556 |

**Source Gate C failed.** Gate C required lower specimen-equal MAE than both regression baselines, higher pooled capture than both density policies, and strict capture wins in at least half of the error-bearing specimens against each density policy. Ridge passed the ranking checks and beat one-feature operating-density Ridge on specimen-equal regression MAE. Its specimen-equal numerical MAE was **58.13% higher** than always predicting zero, and it lost that comparison on all 18 holdouts. Sparse errors made the constant-zero regressor a strong baseline. The operating-count density *ranking* uses a raw count per mm². The related *regression* baseline is a one-feature Ridge fit within each source fold.

![Source ranking chart showing Ridge at 110, three challengers below Ridge, and the label-aware bound at 169 of 174](../../images/ce-breast-ranking.svg)

The bounded challenger comparison exactly reproduced the historical source captures. Logistic (**105/174**), pairwise (**104/174**) and rank fusion (**102/174**) all captured fewer units than Ridge. Their paired gains versus Ridge were −5 [−10, −1], −6 [−12, −1] and −8 [−17, +1] error units. Uniform random averaged **37.151/174** in 1,000 matched draws. The label-aware oracle at **169/174** is a source-only upper bound using the references. Logistic needed at least 119 units and eight strict specimen wins against Ridge, among other criteria. It recorded zero wins and did not qualify. No alternate ranker was deployed on melanoma. [All source capture values and uncertainty summaries](../../results/ce-source-ranking.csv)

## 2. Label-free melanoma selection and supervision

A prospective continuation amendment preserved the failed source gate and allowed a technically valid weak predictor to be tested downstream as an exploratory comparison. A label-free check on archived Z outputs processed **12 P specimens, 6,855 retained detections and 1,680 complete cells**. Rankings replayed exactly. In all, **760 cells (45.24%)** were outside at least one observed feature range from the six XR breast holdouts used as donors. Area explained 700 flags across five specimens, where recorded values were about 2.20 parts per million below the donor minimum. The measurement review found the same grid, area formula and units for source and target. Area was constant within each specimen and could shift raw predictions by a constant without reordering its cells. Of the 1,680 scores, 215 clipped to zero, all below the top-29 boundary. Median retained count shifted from one to three, and median score-mass density from 9.49 to 21.87/mm². Predictive transfer and the influence of joint feature shifts remain unverified. The Stage 4.5 review recorded these findings and avoided a duplicate Stage 4B operation. Its earlier retrospective-only recommendation preceded the later documented decision to finish the controlled comparison.

CE committed the 29 highest-ranked eligible cells in each of the 12 P specimens **before** opening supervision. Each target policy used **348 regions** totaling **4.691795925266 mm²**. The budget matched physical area. Review time was not measured.

| Commitment and supervised release | Regions |
| --- | ---: |
| CE shared with random B | 71 |
| CE shared with density C | 275 |
| Shared by B, C and CE | 53 |
| CE exclusive of both B and C | 55 |
| Replaced in CE relative to density C | 73 |
| Exact CE regions reused from B or C | 293 |
| CE regions requiring new scoped release | 55 |
| Reviewed-empty CE regions | 170 |

The release cross-checked all 53 three-way overlap records. It included **130 mitotic reference objects** and **93 selective non-mitotic marks**. All **1,392 region-by-flip checks** passed. Reviewed-empty status applies to the released scope. The training code retained the original clipped ownership and ignored-anchor masks. The non-mitotic marks are selective, so the count of these marks is not a count of all background objects.

## 3. Training, deviations and final scoring

The design paired seeds **42 and 43**. Each fit started from Z, used six breast crops per update, Adam and the original 500-update OneCycle schedule. B, C and CE also used six 512 × 512 target crops per update and target loss weight 1.0, using only their respective reviewed regions and the frozen masking rules. BatchNorm statistics stayed frozen. Each fit used the terminal update 500 with original FP32 Apple MPS numerics. Historical A42/B42/C42 were reused only after CE42 matched all **3,000** ordered source-crop fingerprints. A43, B43, C43 and CE43 used the same seed-43 source stream.

| New fit | Accepted updates | Logged optimizer time |
| --- | ---: | ---: |
| CE42 | 500 | 1 h 04 m 40 s |
| A43 | 500 | 14 m 58 s |
| B43 | 500 | 1 h 03 m 16 s |
| C43 | 500 | 1 h 04 m 44 s |
| CE43 | 500 | 1 h 03 m 36 s |

The five accepted fits totaled **4 h 31 m 14 s** of logged update time. This sum excludes setup, pauses and discarded work. [Exact timing records](../../results/training-times.csv)

| Event | Documented resolution |
| --- | --- |
| Supervision v1 rejected the allowed archive path before scientific input access. | A separately qualified v2 applied the existing archive-specific access policy and completed the same scoped release. The failure remains in the archive. |
| Initial fixed storage requirements blocked the training launch. | A storage-only amendment used measured checkpoint needs and retained disk-write and checkpoint integrity checks. Scientific settings stayed the same. |
| B43 stopped during checkpoint verification after logging update 100. | The last committed state was update 50. A separate recovery authenticated that checkpoint, restored model, optimizer, random-number and log state and continued from update 51. The uncommitted update-100 state and discarded work remain outside the reported fit. The precise cause of the original metadata change was unresolved. |
| Optional MPS graph-dump warnings appeared. | Completed training and export receipts verified the native execution despite the warnings. |

The image-only stage sealed **50 new records** and reused **40 archived records byte for byte**, producing nine models × ten E specimens. Export and scoring took about **3 m 09 s** and **17.49 s** in the measured execution intervals. Scoring reproduced Z/A42/B42/C42 exactly before scoring the new records. [Full score table and original gates](../../RESULTS.md#v29g-ce-status) · [Evaluation definitions](../evaluation.md)

The result supports a downstream AP improvement over density selection under this fixed design. The gain was below the required margin. Mean AP and mean count MAE favored source-only A over CE. CE reduced mean count MAE versus both target-policy controls, with a two-seed improvement versus random and a mixed result versus density. Direct melanoma regional error capture and independent external validation remain untested.

## Proposed next question

A separate, **unexecuted** analysis could compare the reference-defined melanoma regional count-error units captured by the existing B, C and CE footprints using their common physical budget and frozen absolute count-error definition. The comparison would need valid reference coverage of the selection universe, or a prospective probability sample with known inclusion probabilities. Coverage of selected cells alone cannot establish the share of all errors captured. Relative capture should be paired by specimen. Claims about individually confirmed false positives would need suitable adjudication because non-mitotic annotations are selective. This proposal leaves the completed detector results and all original advancement criteria in place.

[Limits of the claims](../limitations.md) · [Reproduce the public materials](../reproducibility.md)
