# Breast-to-melanoma mitosis detection with MIDOG++

We studied whether a detector trained on breast tissue could find and count mitotic figures in melanoma. We compared ordinary continued training with methods that select a small, equal area of melanoma tissue for review. The completed count-error experiment tested whether reviewing regions where a breast-trained model expected its counts to be wrong would improve melanoma detection. It improved ranked detection over density selection in both training seeds, with a mean gain below the required margin.

[Main results](#main-results) · [Experiment chapters](EXPERIMENTS.md) · [Completed CE experiment](#current-experiment) · [Train the detector](code/TRAINING.md) · [Research code](code/README.md) · [Reproducibility](docs/reproducibility.md)

| Breast carcinoma · training domain | Melanoma · transfer domain |
| --- | --- |
| ![Breast carcinoma tissue with a green box around a published mitotic figure candidate](images/midogpp-breast-example.png) | ![Melanoma tissue with a green box around a published mitotic figure candidate](images/midogpp-melanoma-example.png) |

**Real MIDOG++ tissue.** Both crops are from Fig. 1 of Aubreville et al. The authors marked the candidates with green boxes. These fields illustrate the two tissue domains. [Original figure and crop credits](images/ATTRIBUTION.md) · [Dataset paper](https://doi.org/10.1038/s41597-023-02327-4)

A **mitotic figure** is the visible appearance of a cell dividing. Counting these figures in stained tissue gives information about how actively cells are proliferating. A detector has to find small objects in busy tissue and distinguish them from similar structures. A model trained on one tumor type can struggle when tissue, staining or scanner characteristics change. [Dataset paper](https://doi.org/10.1038/s41597-023-02327-4)

![Workflow from training on breast images, through label-blind melanoma region selection, to separate melanoma development evaluation](images/workflow.svg)

## What we tested

- **Strong source controls.** Compare the frozen breast detector Z with A, the same detector after ordinary source-only continuation.
- **Equal-area acquisition.** Compare random cells B, confidence-density cells C and count-error-guided cells CE. Control source exposure, optimizer updates and reviewed area.
- **Other approaches.** Investigate threshold recoverability, spatial disagreement, hard-negative reranking, and an explicit background-loss correction. The [experiment journey](EXPERIMENTS.md) covers completed, failed and deferred work.

## Main results

**Completed V2.9G-CE comparison on melanoma E.** All nine models were evaluated on the same ten development regions. The continuation rows below average seeds 42 and 43 at update 500. Point average precision (AP) summarizes ranked detections matched within 7.5 µm. F1 balances precision and recall. Count MAE measures how far the count is from the reference per region, regardless of the direction of the error. F1 and count MAE use the same strict score cutoff, **>0.575**.

| Model | Technique | Point AP | F1 | Count MAE | Recorded training time |
| --- | ---: | ---: | ---: | ---: | ---: |
| Z | Frozen breast detector | 0.6942 | 0.6512 | 2.50 | 15 h 35 m full source history |
| A mean | Breast-only continuation | 0.7220 | 0.6823 | 3.35 | 15 m 36 s / 14 m 58 s |
| B mean | Random selection | 0.7096 | 0.6465 | 5.25 | 1 h 04 m 01 s / 1 h 03 m 16 s |
| C mean | Confidence-density selection | 0.6884 | 0.6388 | 4.00 | 1 h 04 m 04 s / 1 h 04 m 44 s |
| CE mean | Predicted count-error selection | 0.7118 | 0.6509 | 3.60 | 1 h 04 m 40 s / 1 h 03 m 36 s |

CE improved point AP over C in both seeds. The mean gain of **+0.0235** fell short of the required **+0.030**, despite a paired 95% interval of **[+0.0116, +0.0391]**. CE had lower mean count MAE than B and C. Source-only A had higher mean AP and lower count MAE than CE, and Z had the lowest count MAE. The listed continuation times are logged update sums for seeds 42 / 43. Z was an intermediate checkpoint at update 6,840 in a longer source run. [Full results including precision, recall, FP/mm² and gates](RESULTS.md#v29g-ce-status) · [Exact timing records](results/training-times.csv)

![Mean change in AP and count MAE from using CE, with paired intervals and a reference line for no change](images/ce-melanoma-effects.svg)

<details>
<summary>Earlier seed-42 V2.9G and half-weight V2.9H comparison</summary>

**Melanoma E development cohort, ten regions of interest (ROIs).** Seed 42 for continuation. All continuation rows use the V2.8 Z start and terminal update 500. Point average precision (AP) summarizes confidence-ranked detection with 7.5 µm matching. F1 balances precision and recall. Count MAE is the average absolute counting error per ROI. F1 and count MAE use scores strictly above 0.575.

| Version | Technique | Point AP | F1 | Count MAE | Training time | Outcome |
| --- | --- | --- | --- | --- | --- | --- |
| V2.9G | **Z** · Frozen Z | 0.694 | 0.651 | 2.50 | 15 h 35 m full source run | Frozen baseline |
| V2.9G | **A** · Source continuation | 0.750 | 0.694 | 3.90 | 15 m 36 s steps | Source control |
| V2.9G | **B** · Random | 0.734 | 0.649 | 6.50 | 1 h 4 m 01 s steps | Random comparator |
| V2.9G | **C** · Density | 0.710 | 0.653 | 4.50 | 1 h 4 m 04 s steps | Density gate failed |
| V2.9H | **B_half** · Random, weight 0.5 | 0.588 | 0.485 | 9.90 | 1 h 4 m 20 s steps | Mixed weight result |
| V2.9H | **C_half** · Density, weight 0.5 | 0.716 | 0.657 | 4.10 | 1 h 5 m 01 s steps | Mixed weight result |

Training durations are recorded. “Steps” sums logged update time. V2.8’s **15 h 35 min** is the complete source history, which reached update 15,200. The Z detector scored here was selected at **epoch 90/update 6,840**. A ranked highest in this comparison, with count MAE rising from 2.50 for Z to 3.90. Density C missed the frozen gain requirement against random B. At half weight, C-half outscored B-half, but remained below A.

Find [precision, recall and false positives per mm²](RESULTS.md#v29g-and-v29h--strict-0575), [breast results](RESULTS.md#reference-detector-on-breast), [every continued model and seed](RESULTS.md), and [exact training-duration records](results/training-times.csv) in the results archive. The separate breast evaluation and early E experiment used different cohorts or cutoff rules.

![Melanoma E comparison of ranked point AP, fixed-cutoff F1 and count MAE for Z, A, B, C, B half and C half](images/pilot-ranking.svg)

</details>

## Research timeline

![Six chapters from the initial baselines and region selection to the completed CE experiment](images/timeline.svg)

## What we learned

- Source error capture and numerical accuracy are different. The final Ridge model captured 110 of 174 breast-source error units and beat both density rules. Its numerical estimates had higher average error than always predicting zero. The earlier V2.3B selector also missed its specimen-consistency requirement.
- The V3.0 count audit, V3.1 verifier, and V3.2 background correction all failed their scientific advancement gates. Some passed their engineering checks and ran to completion.
- Better ranking can coexist with worse counts at a fixed cutoff. E has been reused for development, and patient and parent-slide grouping is unresolved. These results describe the evaluated specimens. [Limitations](docs/limitations.md)

## Current experiment

**The original frozen Ridge CE experiment is complete.** The breast validation, label-blind melanoma selection, matched detector training and final scoring all finished. Technical scoring passed. Scientific advancement failed. Direct melanoma error capture and predictive transfer are still open questions. A comparison of actual regional error captured by the existing B, C and CE footprints is proposed and unexecuted. [Completed CE chapter](docs/experiments/06-current-count-error.md)

## Hardware and reproducibility

Historical training ran on a MacBook Air M4 with 16 GiB unified memory using PyTorch MPS. Measures in this repository distinguish a whole run, a timed stage and a sum of logged steps. Use the [training guide](code/TRAINING.md) to run the breast-training or melanoma-adaptation recipes. The [research code](code/README.md) also includes region selection and the final point scorer. You can try the trainer on invented data before supplying your own authorized inputs.

[Results](RESULTS.md) · [Experiments](EXPERIMENTS.md) · [Dataset](docs/dataset.md) · [Methods](docs/methods.md) · [Evaluation](docs/evaluation.md) · [Reproduce the figures and demo](docs/reproducibility.md) · [GitHub upload guide](GITHUB_UPLOAD_GUIDE.md)

[Release validation](docs/validation.md) · [Figure credits](images/ATTRIBUTION.md)
