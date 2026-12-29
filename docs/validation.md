# Release validation

[Overview](../README.md) · [GitHub upload guide](../GITHUB_UPLOAD_GUIDE.md) · [Results](../RESULTS.md)

## What passed

| Check | Result |
| --- | --- |
| Experiment coverage | Six chapters cover the historical experiment families, including negative results, interrupted runs, technical checks and deferred work. The CE fit and export entry comes from the earlier verified completion snapshot. |
| Scientific records | Checked 2,510 aggregate observations, 422 populated metrics across 42 model/cohort rows, and 275 retrospective threshold rows. Verified the six headline comparison rows. The early V2.4/V2.5 operating FP densities use the exact V2.6B anchor replay. |
| Time and resource records | Checked 121 records including measured, estimated, unavailable and inapplicable timings. The archive preserves 306 training-loss windows and five memory measurements. Technical runs and calibration have their own labels. |
| Readability and rendering | Verified the Markdown links and headings, rendered all 17 charts and eight diagrams, and checked the README in a local browser at 400 px and 1,024 px. Tables can scroll within a narrow page. The hosted GitHub view can be checked after upload. |
| Image rights and fidelity | Confirmed the published figure’s CC BY 4.0 terms, figure credit and source JPEG. Both cropped PNGs match the decoded original pixels. [Image credits](../images/ATTRIBUTION.md) |
| Reproducibility | The included CPU demo reproduces its expected results from invented inputs. Charts regenerate from the included aggregate files. |
| Release contents | The package contains summaries, documents, visuals and portable scripts. The inventory excludes raw data, labels, credentials, model predictions, weights and experiment work directories. |

## Evidence and release limits

- The melanoma E comparisons are development evidence. Patient and parent-slide relationships remain unresolved. Precise timings, checkpoint hashes, and other measurements are missing for some historical runs.
- Individual specimen records, raw predictions and detailed private diagnostics remain in the research archive. The figure credits cover the published example and the two crops. They do not cover project detection overlays or individually labeled lookalikes.
- The CE entry records the completed auxiliary breast fit and image-only export. Held-out accuracy, Ridge usefulness, transfer to Z and downstream melanoma effects remain unreported.
- Before public release, confirm the author credits, visibility, and the license for original project material. The microscopy credits document their separate license. [Release scope](publishing.md)
