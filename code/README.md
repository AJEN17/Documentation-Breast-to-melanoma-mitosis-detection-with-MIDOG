# Training code and results

[Project overview](../README.md) · [Final CE results](../RESULTS.md#v29g-ce-status) · [Experiment history](../EXPERIMENTS.md)

**Want to train the detector?** Start with the [training guide](TRAINING.md) and [train.py](train.py). You can run the original breast training recipe, the auxiliary breast fit, or a matched V2.9G continuation. The guide includes a small run you can try with invented images.

The rest of this folder contains the code for evaluating a trained model and checking the final experimental results.

## Run a small example

From the repository root, use Python 3.11–3.13. The example runs on CPU with invented points and boxes.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r code/requirements.txt
python code/demo.py
(cd code && python -m unittest discover -s tests -v)
```

The example fits the region selector on four invented source specimens, compares the source ranking rules, then scores a toy nine-model panel. One toy detector gets the count right while both missing a mitosis and adding a false detection. This is the same reason the study reports point AP and count error separately. The full-model CPU tests are skipped with the basic requirements. Use the detector dependencies to test the emitter and run short source and adaptation fits.

```sh
python -m pip install -r code/requirements-detector.txt
(cd code && python -m unittest discover -s tests -v)
```

## Find the code for a result

| What you want to trace | Where to look |
| --- | --- |
| Train V2.8, the auxiliary detector, or an A/B/C/CE continuation | [train.py](train.py), [training.py](midog_ce/training.py) and [training guide](TRAINING.md) |
| V2.8 RetinaNet, anchors, losses, Adam and learning-rate schedule | [detector.py](midog_ce/detector.py) and [source crops](midog_ce/crops.py) |
| Image tiling, local box suppression and whole-image candidate merging | [inference.py](midog_ce/inference.py) and [postprocess.py](midog_ce/postprocess.py) |
| How random B, density C and CE chose regions under equal area | [B/C selection](midog_ce/acquisition.py) and [Ridge features, clipping and selection](midog_ce/selector.py) |
| How Ridge was fitted, how source folds were separated, and how it compared with constant zero | [source_validation.py](midog_ce/source_validation.py) · [Published source regression table](../results/ce-source-regression.csv) |
| Logistic, pairwise, rank fusion, repeated random and label-aware oracle | [source_comparison.py](midog_ce/source_comparison.py) · [Published source ranking table](../results/ce-source-ranking.csv) |
| Partial-label anchor masks, target loss and the shared source/target update | [adaptation.py](midog_ce/adaptation.py) |
| One-to-one matching at 7.5 µm, ranked AP and operating metrics at strict `>0.575` | [point_metrics.py](midog_ce/point_metrics.py), [ranked_ap.py](midog_ce/ranked_ap.py) and [scoring.py](midog_ce/scoring.py) |
| The paired intervals, arithmetic seed means and original CE advancement rules | [scoring.py](midog_ce/scoring.py) · [Published contrasts](../results/ce-contrasts.csv) · [Gate decisions](../results/ce-gates.csv) |

## Input formats used by the code

- The emitter takes a model, a caller-supplied image path, native `(x, y)` spacing in µm, RGB normalization, device and anchors. It returns native `[x, y, score, tile_x, tile_y]` prediction rows before whole-ROI suppression. There are no model weights in this repository.
- The Ridge selector takes retained native `[x, y, score, …]` predictions after whole-ROI suppression. It uses complete 512 × 512 cells and anisotropic spacing. Source validation takes already prepared reference boxes and a complete-review flag. CE selection uses the fitted predictor’s clipped scores and the frozen area rule.
- The scorer takes a dictionary of nine model identities (`Z`, `A42`, `B42`, `C42`, `CE42`, `A43`, `B43`, `C43`, `CE43`) mapped to per-specimen records. Each record has native `dimensions`, `spacing_um` and `raw_predictions`. A separate dictionary contains reference centers in native `(x, y)` coordinates. The `score_fixture` function in [demo.py](demo.py) shows the shape of both inputs.
- The update function takes source and optional target objects with `batch_at`. The detector test in [test_detector.py](tests/test_detector.py) shows how to pass a batch, apply the target mask and run one update. It uses the frozen BatchNorm statistics and the 500-update schedule horizon.

The public package preserves the core computations and uses ordinary package imports. [SOURCE_MAP.json](SOURCE_MAP.json) records the source hashes and changes made for this layout. The study’s original launchers handled verified inputs, historical replay and checkpoint recovery. They and the study-specific weights, images, annotations, predictions and supervision files remain in the research archive. The examples and tests exercise the code and check the reported gate decisions from the released CSVs. Repeating the exact scientific runs needs the original authorized inputs and frozen execution packages. [Reproducibility guide](../docs/reproducibility.md)

## Code credits

The detector and crop code derive from MIDOG++ and the FastAI-era reference implementation. The public detector module documents the change to initializer loading. The vendored point matcher is from evalutils 0.3.1. This repository carries the original notices for [MIDOG++](licenses/MIDOGpp-MIT.txt), [FastAI](licenses/fastai-Apache-2.0.txt) and [evalutils](licenses/evalutils-MIT.txt). These notices cover the respective upstream material. The repository’s original study code and documentation have no selected project-wide license. Dataset and image rights are documented separately. [Release scope](../docs/publishing.md)
