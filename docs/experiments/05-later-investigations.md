# 5. Later investigations

[Experiment index](../../EXPERIMENTS.md) · [Scientific comparisons](../../RESULTS.md#later-investigations)

## V3.0 spatial disagreement count audit

Would spatial disagreement between the archived Z and A outputs identify areas worth reviewing for count correction? This was a retrospective simulation on complete E cells with a fixed review area and no new training. Spatial disagreement had MSE about 27.33 versus about 26.59 for the strongest audited comparator, count disagreement. Raw Z on the same complete-cell support had MSE 11.20. V3.0 did not advance. Its support and MSE should stay separate from full-ROI count MAE.

![All equal-area count audit policies with raw Z on the same complete-cell support](../../images/spatial-audit.svg)

## V3.1, V3.1A/B, frame-0 and scorer recoveries

The verifier reweighted existing candidates instead of generating new ones. Two seeds compared uniform negatives against high-score unmatched background examples in training, then applied the four verifiers to the same E proposal identities. An initial MPS failure, a separate TIFF export issue, and an exact-baseline scoring failure preceded the final recovered evaluation. The run records preserve those failures. V3.1A completed the four verifier fits, with a measured series wall time of about 5 m 12 s including proposal preparation. Each verifier ran 500 updates.

All five original scientific criteria failed. Seed 42 hard negatives gave poorer AP than its uniform control and seed 43 hard negatives gave better AP than its paired control. The mean barely missed its paired improvement margin and was below original Z. A confidence verifier cannot create a candidate where the original proposal stage emitted none.

![Hard-negative and uniform-negative verifier AP and count error by seed](../../images/verifier-seeds.svg)

## V3.2 ordinary versus reviewed-background continuation

The original run aborted on MPS. Recovery kept a common CPU FP32 loss calculation path and MPS model and optimizer operations in both arms. The intervention restored the reviewed-background loss sentinel when all augmented source crops in a batch had empty annotation tensors. Two seeds and two paired recipes, 500 updates each, completed in **59 m 58 s** of series wall time. Image-only output and joint scoring replayed the exact frozen baselines on E and six breast ROIs.

The correction’s mean E point AP was below its matched legacy comparators. FP density and count MAE guards failed, with recall and breast retention passing. Overall **advancement failed**. [Per-seed E and breast tables](../../RESULTS.md#v32-full-detector-background-loss-correction--seeds-42-and-43)

## Strategy Phases 1–6, A1 and the P gate

Phases 1–4 consolidated evidence and identified a within-region ranking hypothesis. Phase 5 and its independent review clarified the matched controls and prospective constraints. Phase 6 and A1 checked score-gap algebra, parameter updates, pairing and optimizer behavior on invented fixtures. They did not establish effective supervision on real P. The production census and detector fits were deferred.

The separately completed P support gate tested whether a frozen Z reranker would have enough reviewed support under one existing random footprint. It found 21 usable positives, four usable hard backgrounds, zero eligible below-cutoff positive proxies of the required class and zero specimens providing both useful error classes. The frozen minima were 24, 24, 12 and four. The team stopped this specific reranker proposal. A later independent reassessment retained the negative findings and reframed V2.9G-CE as a separate downstream question. [Count-error experiment](06-current-count-error.md)
