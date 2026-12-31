"""Exercise the released selector and scorer with invented data."""
from copy import deepcopy
import json

from midog_ce import scoring, selector, source_comparison, source_validation


def source_fixture():
    predictions, references = {}, {}
    for i in range(4):
        name = f"toy-breast-{i}"
        predictions[name] = {
            "file": name,
            "dimensions": [1536, 1024],
            "spacing_um": [0.25, 0.5],
            "raw_predictions": [[100, 100, 0.50 + i * 0.01], [700, 100, 0.85]],
        }
        references[name] = {
            "shape": [1536, 1024],
            "spacing": [0.25, 0.5],
            "review_complete": True,
            "scanner": "invented",
            "boxes": [[90, 90, 110, 110], [690, 90, 710, 110]],
        }
    return predictions, references, {"toy-detector-training"}


def score_fixture():
    truth = {"toy-A": [(100, 100), (220, 220)], "toy-B": [(150, 150)]}
    template = {"dimensions": [512, 512], "spacing_um": [0.25, 0.5]}
    baseline = {
        "toy-A": dict(template, raw_predictions=[[100, 100, .91], [400, 400, .80], [220, 220, .575]]),
        "toy-B": dict(template, raw_predictions=[[150, 150, .60]]),
    }
    adapted = deepcopy(baseline)
    adapted["toy-A"]["raw_predictions"] = [[100, 100, .91], [400, 400, .56], [220, 220, .87]]
    predictions = {"Z": deepcopy(baseline)}
    for policy in (*scoring.CONTROLS, "CE"):
        for seed in scoring.SEEDS:
            predictions[f"{policy}{seed}"] = deepcopy(adapted if policy == "CE" else baseline)
    return predictions, truth


def main():
    records, references, fit_ids = source_fixture()
    panels, _ = source_validation.support_panel(records, references, fit_ids)
    ridge, validation = source_validation.grouped_analysis(panels, fit_ids)
    comparison = source_comparison.run(panels, fit_ids, historical=False)
    width, height, cells, _ = panels[0]
    footprint = selector.select(cells, ridge.predict(cells), width, height)
    predictions, truth = score_fixture()
    score = scoring.evaluate(predictions, truth, draws=50, cohort="invented example")
    print(json.dumps({
        "source": {"folds": validation["n_specimen_groups"], "toy_regions_selected": len(footprint),
                   "example_capture": {name: row["units"] for name, row in comparison["ranking"].items()}},
        "detector": {key: score["models"][key] for key in ("Z", "CE42")},
        "note": "Invented data. The historical results are in RESULTS.md and results/.",
    }, indent=2))


if __name__ == "__main__":
    main()
