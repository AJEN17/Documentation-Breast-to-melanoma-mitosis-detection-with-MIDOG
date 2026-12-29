# Breast-to-melanoma mitosis detection with MIDOG++

We studied whether a detector trained on breast tissue could find and count mitotic figures in melanoma. We compared ordinary continued training with methods that select a small, equal area of melanoma tissue for review. The strongest ranking in the main development comparison came from continuing training on breast tissue. Counting error increased at the frozen cutoff.

[Main results](#main-results) · [Experiment chapters](EXPERIMENTS.md) · [Current experiment](#current-experiment) · [Reproducibility](docs/reproducibility.md)

| Breast carcinoma · training domain | Melanoma · transfer domain |
| --- | --- |
| ![Breast carcinoma tissue with a green box around a published mitotic figure candidate](images/midogpp-breast-example.png) | ![Melanoma tissue with a green box around a published mitotic figure candidate](images/midogpp-melanoma-example.png) |

**Real MIDOG++ tissue.** Both crops are from Fig. 1 of Aubreville et al. The authors marked the candidates with green boxes. These fields illustrate the two tissue domains. [Original figure and crop credits](images/ATTRIBUTION.md) · [Dataset paper](https://doi.org/10.1038/s41597-023-02327-4)

A **mitotic figure** is the visible appearance of a cell dividing. Counting these figures in stained tissue gives information about how actively cells are proliferating. A detector has to find small objects in busy tissue and distinguish them from similar structures. A model trained on one tumor type can struggle when tissue, staining or scanner characteristics change. [Dataset paper](https://doi.org/10.1038/s41597-023-02327-4)

![Workflow from training on breast images, through label-blind melanoma region selection, to separate melanoma development evaluation](images/workflow.svg)

## What we tested

- **Strong source controls.** Compare the frozen breast detector Z with A, the same detector after ordinary source-only continuation.
- **Equal-area acquisition.** Compare random cells B and confidence-density cells C. Control source exposure, optimizer updates and reviewed area.
- **Other approaches.** Screen predicted count error, threshold recoverability, spatial disagreement, hard-negative reranking, and an explicit background-loss correction. The [experiment journey](EXPERIMENTS.md) covers completed, failed and deferred work.

## Main results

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

## Research timeline

![Six chapters from the initial baselines and region selection to the prospective CE experiment](images/timeline.svg)

## What we learned

- A regional selector can capture more errors in total and still miss a requirement for gains across individual specimens. V2.3B did.
- The V3.0 count audit, V3.1 verifier, and V3.2 background correction all failed their scientific advancement gates. Some passed their engineering checks and ran to completion.
- Better ranking can coexist with worse counts at a fixed cutoff. E has been reused for development, and patient and parent-slide grouping is unresolved. These results describe the evaluated specimens. [Limitations](docs/limitations.md)

## Current experiment

**V2.9G-CE auxiliary fit and export passed verification.** In the verified snapshot, the breast-only fit completed 5,670 updates in **5 h 57 m 16 s**, and all **18** held-out prediction files passed verification. Ridge fitting, transfer to Z and melanoma adaptation remain unreported in this package. [Current experiment chapter](docs/experiments/06-current-count-error.md)

## Hardware and reproducibility

Historical training ran on a MacBook Air M4 with 16 GiB unified memory using PyTorch MPS. Measures in this repository distinguish a whole run, a timed stage and a sum of logged steps. The portable example uses invented data and runs on CPU.

[Results](RESULTS.md) · [Experiments](EXPERIMENTS.md) · [Dataset](docs/dataset.md) · [Methods](docs/methods.md) · [Evaluation](docs/evaluation.md) · [Reproduce the figures and demo](docs/reproducibility.md) · [GitHub upload guide](GITHUB_UPLOAD_GUIDE.md)

[Release validation](docs/validation.md) · [Figure credits](images/ATTRIBUTION.md)
