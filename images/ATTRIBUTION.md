# Image attribution and coverage

[Overview](../README.md) · [Dataset](../docs/dataset.md)

## Published microscopy example

**MIDOG++ figure 1** — Marc Aubreville and co-authors, *A comprehensive multi-domain dataset for mitotic figure detection*, Scientific Data 10, 484 (2023, corrected publication 2024), DOI `10.1038/s41597-023-02327-4`. [Article and source](https://doi.org/10.1038/s41597-023-02327-4) · [Repository-hosted PDF used for extraction](https://dspace.library.uu.nl/bitstream/handle/1874/449898/s41597-023-02327-4.pdf?isAllowed=y&sequence=1) · [Rights and image credit metadata](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC10368709/fullTextXML) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

![Ten published MIDOG++ tissue fields with green boxes centered on mitotic figure candidates](midogpp-published-figure-1.jpeg)

The article grants CC BY 4.0 for included images unless a separate credit indicates otherwise. The figure’s caption and JATS record contain no separate third-party credit. The JPEG was extracted intact from the article PDF without retouching, cropping, replacing labels or accessing the study TIFFs. It is 1903 × 794 pixels and shows candidates from all Table 1 domains. García-Salmerón et al. reproduced these same tiles with domain labels. Visual comparison confirms that the top-left tile is breast carcinoma and the third tile in the bottom row is melanoma. No specific lookalike class was assigned to the boxed examples. [Labeled Fig. 1, page 5](https://www.degruyterbrill.com/document/doi/10.1515/jib-2024-0049/pdf#page=5)

The README displays two crops from the original JPEG. Crop coordinates below are zero-based and use an exclusive right and bottom edge. The 360 × 360 PNG files preserve the decoded pixels exactly. Both adaptations retain CC BY 4.0 and the same source credit.

| File | Original panel | Crop (left, top, right, bottom) | SHA-256 |
| --- | --- | --- | --- |
| [Breast carcinoma](midogpp-breast-example.png) | Top row, tile 1 | (1, 1, 361, 361) | `1215a61e11fcc2493b95fef5eb994fc57fd66ad4ebe8c5b54b4da31cf14d14ed` |
| [Melanoma](midogpp-melanoma-example.png) | Bottom row, tile 3 | (766, 432, 1126, 792) | `bf300a0a437e301e28fda4962eec1ca81fa4cdf68fd07a0e84486faae75727c3` |

Project detection overlays and individually identified lookalikes require evidence and release clearance. The repository uses published illustrations of tissue and mitotic-figure candidates.

## Original project figures

The data charts and vector workflows were generated for this documentation. The CE update adds two aggregate plots and updates two diagrams. It reuses the credited published tissue images. They have no embedded specimen imagery or third-party graphical assets. The chart data come from the included aggregate tables and verified historical step summaries. [Figure generation script](../scripts/make_figures.py) · [Metric provenance](../results/provenance.json)

**Integrity record.** Extracted JPEG SHA-256 `5f0f65a6021fdaf1083be04ebc6083439445cde86c1ba3649b22d320d76f2bfd`. Publisher PDF copy SHA-256 `4c81c0c317dd69cfee65be4ab6b86b7e29ca7ace16a4df81b785653068db700d`. The corresponding JATS figure label is Fig. 1. The PDF graphic was extracted unchanged.
