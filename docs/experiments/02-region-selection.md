# 2. Region selection

[Experiment index](../../EXPERIMENTS.md) · [Capture results](../../RESULTS.md#region-selection-and-error-capture)

**Question.** Could a fixed area of expert review cover more counting mistakes if the model helped select the regions?

![Random, density and predicted count-error strategies use the same number of reviewed regions](../../images/region-selection.svg)

## Day 3 and V2.3/V2.3A

Day 3 tested a first count-error predictor using six breast error-fit ROIs and an exploratory melanoma comparison. Learned and density ranking tied at 61 captured breast error units. The melanoma gains over density were small. These were selection analyses with the early XR model fixed.

V2.3 prepared the regional error design. V2.3A used a label-aware oracle and random, confidence-density and uncertainty comparators on 30 breast out-of-fold ROIs. The main area ledger held the selection at about **11.87 mm²** across 990 cells. Operating density captured 113 of the 154 available net count-error units, uncertainty captured 104, and the count oracle captured all 154. The oracle shows what can be captured with knowledge of the answers. It is unavailable before annotation.

## V2.3B Ridge

The Ridge predictor used regional features from the detector’s output rather than accessing target labels during selection. Under the primary policy it captured 122 units, nine more than operating density. It improved only **8 of 28** error-bearing specimens, below the required **14**, and the historical decision was **NO-GO**. Upstream detector exposure and the concentration of gain narrowed the inference. There was no new detector fit for either V2.3 selection experiment.

![Source count-error capture across random, density, uncertainty, Ridge and oracle baselines](../../images/region-error-capture.svg)

## V2.4 / V2.4A–B zero-shot transfer

The V2.4 preparation and V2.4A/B execution reused the V2.2 Fold 0 checkpoint at update 6,480. The ten melanoma E ROIs yielded ranked point AP **0.5285**, F1 **0.4892** and count MAE **5.80**, with operating score strictly >0.150. At a much lower diagnostic floor the predictions covered **150 of 162** references, with **4,576 false positives**. This highlighted score ordering and false-positive burden. The predeclared transfer decision was **INCONCLUSIVE**. See [the scored transfer table](../../RESULTS.md#v24-and-v25--strict-0150).
