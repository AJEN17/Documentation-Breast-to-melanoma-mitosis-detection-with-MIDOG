# 4. Domain adaptation

[Experiment index](../../EXPERIMENTS.md) · [Melanoma results](../../RESULTS.md#melanoma-e-development-results)

**Question.** Does a small fixed area of reviewed melanoma help beyond ordinary continued breast training?

## V2.5, V2.5A and V2.5B1–B4

This pilot compared continued source training with random P adaptation, starting with V2.2 Fold 0. Two seeds, 42 and 43, each completed two 1,000-update branches. The shared source slot matched. The adaptation branch replaced the second breast crop with one reviewed melanoma crop. V2.5A was synthetic qualification. B1 exercised custody verification, B2 committed geometry, B3 handled the scoped review release, and B4 completed input readiness, startup recovery, training, image-only export and scoring.

The four process receipts report approximately 17–37 minutes per branch. Random adaptation improved paired operating F1 on average, with lower ranked AP in both seeds. The absolute F1 margin and count safeguards failed. The scientific decision was **NO-GO**. Compare the two seeds under the same cutoff in [Results](../../RESULTS.md#v24-and-v25--strict-0150).

## V2.6 and V2.6B

These investigations asked whether score placement contributed to the operating losses. The retrospective 55-point grid examined the existing prediction sets without retraining. Good performance at a chosen E cutoff illustrates operating-point recoverability, with a positive selection bias if reported as independent calibration.

![The early transfer threshold sweep and the archived fixed cutoff](../../images/threshold-sweep.svg)

## V2.9 and V2.9A–F

The governance work considered external eligibility, role separation, duplicate patient risk, archived exposure and proposed internal assessments. The study retained P for acquisition and E for development. H remained closed, L reserved and T sealed. Old decision text sometimes described L as a prospective independent assessment. The current record documents prior exposure and unresolved patient/slide grouping. [Dataset governance](../dataset.md)

## V2.9G: random versus density

Start from V2.8 Z. A runs six source crops per update. B and C add six reviewed target crops with the same source sequence. G used 500 updates and seed 42. Random and density each selected 29 complete cells per P ROI, 348 per arm, at about 4.692 mm². The primary contrast was C−B. Both compared with A and Z in development.

![V2.8 Z and the three controlled detector continuations](../../images/controlled-design.svg)

## V2.9H and V2.9I

H changed only the target-loss coefficient from 1.0 to 0.5 for the same B/C acquisitions. B-half and C-half had measured update sums near 64 and 65 minutes. G B/C each took about 64 minutes, whereas A took roughly 16 minutes of logged steps. Source crop exposure matched, and target branches did additional work.

| Version | Technique | Point AP | F1 | Count MAE | Training time | Outcome |
| --- | --- | --- | --- | --- | --- | --- |
| V2.9G | **Z** · Frozen Z | 0.694 | 0.651 | 2.50 | 15 h 35 m full source run | Frozen baseline |
| V2.9G | **A** · Source continuation | 0.750 | 0.694 | 3.90 | 15 m 36 s steps | Source control |
| V2.9G | **B** · Random | 0.734 | 0.649 | 6.50 | 1 h 4 m 01 s steps | Random comparator |
| V2.9G | **C** · Density | 0.710 | 0.653 | 4.50 | 1 h 4 m 04 s steps | Density gate failed |
| V2.9H | **B_half** · Random, weight 0.5 | 0.588 | 0.485 | 9.90 | 1 h 4 m 20 s steps | Mixed weight result |
| V2.9H | **C_half** · Density, weight 0.5 | 0.716 | 0.657 | 4.10 | 1 h 5 m 01 s steps | Mixed weight result |

G C missed the AP margin and the FP-density guard against B. H C-half passed its narrow comparison with B-half. That contrast combined a slight C improvement over its own full-weight model with a large B decline. C-half remained below A. The V2.9I seed-43 replication launcher was technically prepared and lacks a completed scientific result in the reviewed record. The later V2.9G-CE experiment ran separate seed-43 controls at target weight 1.0, alongside the original weight-1.0 seed-42 controls. [Full G/H operating measurements](../../RESULTS.md#v29g-and-v29h--strict-0575) · [Completed CE comparison](06-current-count-error.md)
