# Release validation

[Overview](../README.md) · [GitHub upload guide](../GITHUB_UPLOAD_GUIDE.md) · [Results](../RESULTS.md)

## What passed

| Check | Result |
| --- | --- |
| Experiment coverage | Six chapters preserve the historical experiments, negative results, interrupted runs and deferred work. The CE chapter now runs from the auxiliary fit through the final nine-model evaluation. |
| Scientific records | Preserved 2,510 historical aggregate observations, 42 model/cohort rows and 275 retrospective threshold rows. The CE checks cover all nine model scores, four seed means, 120 paired contrasts, 30 gate rows, eight source ranking policies and three source regression rows. The archived V2.9G control scores agree with the four corresponding CE panel rows. |
| Time and resource records | Checked 126 timing records covering measured, estimated, unavailable and inapplicable timings. The five accepted CE/control fits each include 500 updates. The archive preserves 306 training-loss windows and five historical memory observations. |
| Links and figures | Verified relative Markdown links, headings and the 30 referenced visual assets. Regenerated the aggregate figures from CSVs. Reviewed local mobile-width and desktop-width renderings of the README and the final results table, and the two new plots and two changed diagrams. |
| Image rights and fidelity | The paper figure and its two attributed crops retain their recorded hashes and CC BY 4.0 terms. The CE update adds no study imagery. [Image credits](../images/ATTRIBUTION.md) |
| Reproducibility | The included CPU demo reproduces its expected results from invented inputs. Reported count and detector values are tied to the [aggregate provenance map](../results/provenance.json). |
| Release contents | The update adds documentation and cohort-level aggregates. The staged paths and contents were checked for raw data, protected references, annotations, candidate records, credentials, weights and private execution material. |

## Research code checks

The [public code](../code/README.md) was tested on CPU with invented specimens. The checks cover source grouping, tie handling, candidate suppression, physical point matching, the strict score cutoff, paired intervals, target masks one detector optimizer update, and short source and adaptation fits with checkpoint output. The public scorer also reproduced the archived numerical scorer’s outputs on two synthetic panels. The gate test reproduces all 27 mean and per-seed melanoma advancement decisions from the published aggregate scores. Scientific training, assessment inputs and checkpoint replay remain separate.

## Evidence and release limits

- All E results describe a development-exposed cohort. Patient and parent-slide relationships, predictive transfer and direct melanoma regional error capture remain unresolved. The study did not perform independent external validation.
- Source Gate B passed, source Gate C failed, and CE failed the overall advancement screen. Technical scoring passed. Any interpretation of the positive density comparison must retain the +0.030 advancement margin.
- Some older checkpoint hashes and exact timings are unavailable. Scientific reruns require the owner-held datasets, reference scope, code and checkpoint inputs. The demo and figure regeneration use public files.
- The original project text and scripts have no selected repository-wide license. The published microscopy images have their own license and credits. [Release scope](publishing.md)
