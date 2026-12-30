# Experiments

[Overview](README.md) · [All results](RESULTS.md) · [Reproducibility](docs/reproducibility.md)

The six chapters group related work. Each retains its internal experiment ID and original decision.

![Research sequence from source baselines through the completed count-error experiment](images/timeline.svg)

| Chapter | Internal work | What it established |
| --- | --- | --- |
| [1 · Initial baselines](docs/experiments/01-initial-baselines.md) | Legacy pilot, Day 1, Day 2, Day 2B, V2, V2.1, V2.2 | Baseline transfer was weak. The scanner-expanded source recipe improved held-out breast detection. |
| [2 · Region selection](docs/experiments/02-region-selection.md) | Day 3, V2.3, V2.3A/B, V2.4, V2.4A/B | Regional error capture gave useful diagnostics. Ridge failed the specimen-level consistency criterion. |
| [3 · Improved detector](docs/experiments/03-improved-detector.md) | V2.7, V2.8, V2.8A–D | A reference-aligned source run produced frozen checkpoint Z. |
| [4 · Domain adaptation](docs/experiments/04-domain-adaptation.md) | V2.5, V2.5A/B1–B4, V2.6/B, V2.9, V2.9A–I | Random and density acquisition had conditional effects. Ordinary source continuation was competitive. |
| [5 · Later investigations](docs/experiments/05-later-investigations.md) | V3.0, V3.1/A/B, frame-0 and score recoveries, V3.2 and recovery, strategy Phases 1–6, A1, P support gate, independent reassessment | Three later interventions failed advancement. The tested reranker lacked enough P supervision. |
| [6 · Completed count-error experiment](docs/experiments/06-current-count-error.md) | V2.9G-CE Stages 1–4.5, prospective amendment v1, source ranking comparison, frozen Ridge CE selection and training recovery, nine-model E scoring | Source Gate B passed and Gate C failed. CE beat density on AP in both seeds and missed the overall advancement gate. |

For numbers and metric definitions, start with [Results](RESULTS.md). For archival identity and field locations, use [provenance](results/provenance.json).
