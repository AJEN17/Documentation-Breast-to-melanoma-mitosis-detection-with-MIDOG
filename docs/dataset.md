# Dataset and study roles

[Overview](../README.md) · [Evaluation](evaluation.md) · [Limitations](limitations.md)

MIDOG++ is a public research collection of stained tissue regions from several tumor types, labs and scanners. The publisher describes 503 histological specimens across seven tumor types in the corrected paper. This study examines one narrower transfer question, breast carcinoma to melanoma. [Primary publication](https://doi.org/10.1038/s41597-023-02327-4)

![Publisher’s Fig. 1 showing green-box mitotic-figure candidates across MIDOG++ tissue domains](../images/midogpp-published-figure-1.jpeg)

Figure by Aubreville et al. under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The first tile in the top row shows breast carcinoma. The middle tile in the bottom row shows melanoma. The colored boxes indicate published candidates. [Attribution and extraction record](../images/ATTRIBUTION.md)

| Role | Use in this study |
| --- | --- |
| Breast source training | The early workflow used XR tissue. The later expanded recipe included XR, S360, and CS2. The V2.8 source run used 102 breast specimens. |
| CE auxiliary breast holdouts | Eighteen of the original 102 Z training specimens, six per scanner group. Held out from the separate auxiliary fit and used for the source count-error selector. |
| Breast calibration | Five XR ROIs were reused for choosing source checkpoints and operating thresholds. |
| Breast assessment | Six historically explored XR breast ROIs for the paired V2.8 source assessment and later source-retention comparisons. Early Day 2 used a distinct eight-ROI breast assessment. |
| Melanoma P | Twelve acquisition ROIs. An authorized operation reviews only committed cells inside them. |
| Melanoma E | Ten repeatedly explored development ROIs. The reported melanoma measures come from this role. |
| Melanoma H, L and T | H closed after historical exploration, L reserved with disclosed prior exposure, and T the designated official-split test role. L and T stayed sealed during CE. |

Specimen IDs identify cases in the release. They do not resolve repeated patients or related tissue. The project has no verified crosswalk for patient or parent-slide grouping. The evaluation statements are specimen-level. Reviewed reference scope covers mitoses inside the released ROI, subject to annotation error. Non-mitotic lookalikes were annotated selectively. An unmatched prediction is reference-unmatched and does not necessarily indicate an individually reviewed non-mitosis.

## Access

Get the dataset through the [publisher’s Figshare collection](https://doi.org/10.6084/m9.figshare.c.6615571.v1) and see the [official MIDOG++ repository](https://github.com/DeepMicroscopy/MIDOGpp) for its split file and baseline instructions. Check each asset’s terms at the source and cite the paper. This documentation repository includes the licensed published example figure, two credited crops from that same figure, and aggregate research evidence. Study-specific labels, role manifests, images and weights require a separately approved release or owner-authorized local workflow.
