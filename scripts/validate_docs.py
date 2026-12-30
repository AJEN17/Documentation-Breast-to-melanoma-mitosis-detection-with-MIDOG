"""Check public candidate pages, result schemas, links and self-contained figures."""
from pathlib import Path
from urllib.parse import unquote, urlsplit
import csv
import hashlib
from itertools import product
import json
import math
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
LOCAL_ONLY = {".git", ".venv", "__pycache__"}
IMAGE_EXT = {".svg", ".jpeg", ".jpg", ".png"}
IMAGE_REF = re.compile(r"!?\[[^\]\n]+\]\(([^)\n]+)\)")
PRIVATE_PATTERNS = (
    re.compile(r"/Users/[\w.\-]+/", re.I),
    re.compile(r"(?:TYPE\s+)?AUTHORIZE[- ][A-Z0-9_.-]+(?:[- ]ONCE|[- ]RUN)", re.I),
    re.compile(r"\b(gh[pousr]_[A-Za-z0-9_]{15,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9]{24,})\b"),
    re.compile(r"MIDOG\+\+\.json|B_half\.pth", re.I),
)


def read_csv(name):
    with (ROOT / "results" / name).open(encoding="utf-8", newline="") as path:
        return list(csv.DictReader(path))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def headings(path):
    counts = {}
    result = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        if not re.match(r"^#{1,6}\s", line):
            continue
        slug = re.sub(r"[^a-z0-9_\s-]", "", line.lstrip("# ").lower()).replace(" ", "-")
        suffix = counts.get(slug, 0)
        counts[slug] = suffix + 1
        result.add(f"{slug}-{suffix}" if suffix else slug)
    return result


def check_markdown():
    pages = sorted(path for path in public_paths() if path.suffix == ".md")
    references, inline_images = 0, 0
    image_set = set()
    for file in pages:
        text = path_contents(file)
        for m in IMAGE_REF.finditer(text):
            href = m.group(1).strip().strip("<>")
            pieces = urlsplit(href)
            if pieces.scheme:
                assert pieces.scheme == "https", (file, href)
                continue
            dest = (file.parent / unquote(pieces.path)).resolve() if pieces.path else file
            assert dest.is_relative_to(ROOT) and dest.exists(), (file, href)
            references += 1
            if pieces.fragment and dest.suffix == ".md":
                assert unquote(pieces.fragment) in headings(dest), (file, href, headings(dest))
            if m.group(0).startswith("!"):
                assert dest.suffix in IMAGE_EXT and re.match(r"!\[[^\]\s]", m.group(0)), (file, href)
                inline_images += 1
                image_set.add(dest)
    folder_assets = {p.resolve() for p in (ROOT / "images").iterdir() if p.suffix in IMAGE_EXT}
    assert image_set == folder_assets, ("unused image", folder_assets - image_set)
    return len(pages), references, inline_images, image_set


def public_paths(directory=ROOT):
    for path in directory.iterdir():
        if path.name in LOCAL_ONLY:
            continue
        yield path
        if path.is_dir() and not path.is_symlink():
            yield from public_paths(path)


def path_contents(path):
    return path.read_text(encoding="utf-8")


def check_data():
    aggregate = read_csv("aggregates.csv")
    stable = json.loads(path_contents(ROOT / "results" / "aggregates.json"))
    assert len(aggregate) == len(stable)
    provenance = json.loads(path_contents(ROOT / "results" / "provenance.json"))
    for a, b in zip(aggregate, stable, strict=True):
        assert {k: str(v) for k,v in b.items()} == a, ("aggregate cross-format mismatch", a)
        assert a["source_id"] in provenance and a["source_pointer"].startswith("/")
    for source in provenance.values():
        assert re.fullmatch("[0-9a-f]{64}", source["sha256"])
        assert not path_is_private(source["archive_locator"])
    detectors = read_csv("detectors.csv")
    assert len({r["row_id"] for r in detectors}) == len(detectors)
    assert {"Day2","Day2B","CV","CV-fold","Breast","Early E","G/H","Verifier","Background breast","Background E"} == {
        r["panel"] for r in detectors}
    for row in detectors:
        for name in ("point_AP","F1","precision","recall"):
            if row[name]:
                assert 0 <= float(row[name]) <= 1, row
        if all(row[k] for k in ("TP","FP","FN","F1")):
            tp, fp, fn = (int(row[n]) for n in ("TP","FP","FN"))
            assert math.isclose(float(row["F1"]), 2*tp/(2*tp+fp+fn), abs_tol=1e-14), row
        if row["area_mm2"] and row["FP_per_mm2"] and row["FP"]:
            assert math.isclose(float(row["FP_per_mm2"]), int(row["FP"])/float(row["area_mm2"]), abs_tol=1e-12), row
    timing = read_csv("training-times.csv")
    timing_ids = [row["display_id"] for row in timing if row["display_id"]]
    assert len(timing_ids) == len(set(timing_ids))
    assert {row["training_time_ref"] for row in detectors if row["training_time_ref"]} <= set(timing_ids)
    for row in timing:
        if row["seconds"]:
            assert math.isfinite(float(row["seconds"])) and float(row["seconds"]) >= 0
        assert row["timing_basis"] in {"MEASURED_SUM","MEASURED_ROUNDED","MEASURED_RECORDED","MISSING","ESTIMATE","NOT_APPLICABLE"}
        assert re.fullmatch("[0-9a-f]{64}", row["artifact_sha256"])
    assert len(read_csv("operating-sweep.csv")) == 275
    curves = read_csv("training-curves.csv")

    for row in curves:
        assert row["source_id"] in provenance
        width = 90 if row["source_id"] == "ce_train" else 25
        assert int(row["end_update"]) - int(row["start_update"]) + 1 == width
        assert math.isfinite(float(row["median_loss"])) and float(row["median_loss"]) >= 0
    ce_curves = [row for row in curves if row["source_id"] == "ce_train"]
    for component in ("classification", "regression"):
        assert [int(row["end_update"]) for row in ce_curves if row["component"] == component] == list(range(90, 5671, 90))
    for row in read_csv("resources.csv"):
        assert int(row["bytes"]) > 0 and re.fullmatch("[0-9a-f]{64}", row["source_sha256"])

    return len(aggregate), len(detectors), len(timing)



def check_completed_ce():
    provenance = json.loads(path_contents(ROOT / "results" / "provenance.json"))
    scores = read_csv("ce-scores.csv")
    by_model = {row["model"]: row for row in scores}
    policies = ("A", "B", "C", "CE")
    seeds = ("42", "43")
    expected_models = {"Z"} | {policy + seed for policy, seed in product(policies, seeds)}
    assert len(scores) == len(by_model) == 13
    assert set(by_model) == expected_models | {f"{p} mean" for p in policies}
    historical = {row["row_id"]: row for row in read_csv("detectors.csv") if row["panel"] == "G/H"}
    area = float(historical["Z"]["area_mm2"])
    metrics = ("point_AP", "precision", "recall", "F1", "TP", "FP", "FN", "count_MAE",
               "signed_count_bias", "FP_per_mm2")
    for row in scores:
        model = row["model"]
        assert row["source_id"] in provenance and row["source_pointer"].startswith("/")
        assert (row["n_ROIs"], row["matching_radius_um"], row["operating_cutoff_strict_gt"]) == ("10", "7.5", "0.575")
        assert all(0 <= float(row[m]) <= 1 for m in metrics[:4]), model
        if model in expected_models:
            assert re.fullmatch(r"[0-9a-f]{64}", row["checkpoint_sha256"]), model
            tp, fp, fn = (int(row[m]) for m in ("TP", "FP", "FN"))
            assert tp + fn == 162, model
            expect = {"precision": tp / (tp + fp), "recall": tp / (tp + fn),
                      "F1": 2 * tp / (2 * tp + fp + fn), "signed_count_bias": (fp - fn) / 10,
                      "FP_per_mm2": fp / area}
        else:
            arms = [by_model[row["policy"] + seed] for seed in seeds]
            expect = {m: sum(float(arm[m]) for arm in arms) / 2 for m in metrics}
        for metric, value in expect.items():
            assert math.isclose(float(row[metric]), value, abs_tol=1e-12, rel_tol=1e-9), (model, metric)

    for model, historical_id in {"Z": "Z", "A42": "A", "B42": "B", "C42": "C"}.items():
        assert all(math.isclose(float(by_model[model][metric]), float(historical[historical_id]["count_bias" if metric == "signed_count_bias" else metric]),
                                abs_tol=1e-12) for metric in metrics), model

    contrasts = read_csv("ce-contrasts.csv")
    expected_keys = set(product((*seeds, "mean"), "ZABC", metrics))
    deltas = {}
    for row in contrasts:
        seed = row["seed_or_mean"]
        comparator = row["comparison"].removeprefix("CE-")
        metric = row["metric"]
        key = (seed, comparator, metric)
        assert key in expected_keys and key not in deltas, key
        suffix = " mean" if seed == "mean" else seed
        control = by_model[comparator + suffix if comparator != "Z" else comparator]
        difference = float(by_model["CE" + suffix][metric]) - float(control[metric])
        assert math.isclose(float(row["delta_CE_minus_control"]), difference, abs_tol=1e-12), key
        deltas[key] = difference
        if row["relative_change_pct"]:
            assert math.isclose(float(row["relative_change_pct"]), 100 * difference / float(control[metric]),
                                abs_tol=1e-10), key
        low, high = (float(row[name]) for name in ("paired_95_low", "paired_95_high"))
        assert math.isfinite(low) and math.isfinite(high) and low <= high, key
        assert int(row["boot_draws"]) == 2000 and 0 <= int(row["undefined_draws"]) < 2000, key
        assert sum(int(row[name]) for name in ("CE_better", "CE_worse", "tie", "undefined")) == 10, key
        assert row["source_id"] in provenance, key
    assert deltas.keys() == expected_keys

    gates = read_csv("ce-gates.csv")
    gate_keys = set()
    for row in gates:
        criterion, seed, comparator = (row[name] for name in ("criterion", "seed_or_mean", "comparator"))
        key = (comparator, seed, criterion)
        assert key not in gate_keys and row["source_id"] in provenance, key
        gate_keys.add(key)
        if criterion in {"source_gate_B", "source_gate_C", "overall_CE_advancement"}:
            assert row["status"] == ("PASS" if criterion == "source_gate_B" else "FAIL"), key
            continue
        bound, metric, compare = {
            "mean_AP_gain": (.020 if comparator == "A" else .030, "point_AP", float.__ge__),
            "AP_strictly_positive": (0, "point_AP", float.__gt__),
            "FP_per_mm2_increase": (1, "FP_per_mm2", float.__le__),
            "count_MAE_increase": (.5, "count_MAE", float.__le__),
            "recall_change": (-.03, "recall", float.__ge__),
        }[criterion]
        assert float(row["bound"]) == bound, key
        observed = deltas[seed, comparator, metric]
        assert math.isclose(float(row["observed"]), observed, abs_tol=1e-12), key
        assert row["status"] == ("PASS" if compare(observed, bound) else "FAIL"), key
    assert len(gate_keys) == 30
    density = next(row for row in contrasts if (row["seed_or_mean"], row["comparison"], row["metric"])
                   == ("mean", "CE-C", "point_AP"))
    assert [f"{float(density[k]):.4f}" for k in ("delta_CE_minus_control", "paired_95_low", "paired_95_high")
            ] == ["0.0235", "0.0116", "0.0391"]

    ranking = read_csv("ce-source-ranking.csv")
    assert {row["policy"]: float(row["captured_error_units"]) for row in ranking} == {
        "Frozen Ridge": 110, "Logistic": 105, "Pairwise": 104, "Rank fusion": 102,
        "Retained-score density": 96, "Operating-count density": 68,
        "Random selection mean": 37.151, "Label-aware oracle": 169,
    }
    assert all(row["available_error_units"] == "174" and row["reviewed_regions"] == "484" for row in ranking)
    for row in ranking:
        assert math.isclose(float(row["captured_pct"]), 100 * float(row["captured_error_units"]) / 174), row
        assert row["source_id"] in provenance
    regression = read_csv("ce-source-regression.csv")
    assert [row["specimen_equal_MAE"] for row in regression] == ["0.128271", "0.081117", "0.142556"]
    assert all(row["folds"] == "18" and row["source_id"] in provenance for row in regression)
    fits = [row for row in read_csv("training-times.csv") if row["display_id"].startswith("ce_")
            and row["display_id"] != "ce_auxiliary"]
    assert {row["display_id"] for row in fits} == {f"ce_{name}" for name in ("CE42", "A43", "B43", "C43", "CE43")}
    assert all(row["updates"] == "500" and row["timing_basis"] == "MEASURED_SUM" for row in fits)
    assert math.isclose(sum(float(row["seconds"]) for row in fits), 16274.44, abs_tol=.01)
    return len(scores), len(contrasts), len(gates), len(ranking), len(regression)


def path_is_private(label):
    return label.startswith(("/", "../")) or any(
        forbidden in label.lower() for forbidden in ("_private/", "reference/", "authorization.json"))


def check_assets(images):
    for asset in images:
        if asset.suffix == ".svg":
            root = ET.parse(asset).getroot()
            assert root.tag.endswith("svg")
            assert root.get("viewBox")
            for element in root.iter():
                assert not element.tag.endswith(("script", "foreignObject")), asset
                for key, value in element.attrib.items():
                    if key.endswith("href"):
                        assert value.startswith("#"), (asset, value)
        elif asset.suffix in (".jpg",".jpeg"):
            assert asset.read_bytes().startswith(b"\xff\xd8") and asset.read_bytes().endswith(b"\xff\xd9"), asset
        elif asset.suffix == ".png":
            assert asset.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"), asset
    assert all(r["timing_basis"] not in {"MISSING", "NOT_APPLICABLE"} or not r["seconds"]
               for r in read_csv("training-times.csv"))
    for path in public_paths():
        assert not path.is_symlink(), path
        assert path.suffix.lower() not in {
            ".tiff", ".tif", ".svs", ".ndpi", ".dcm", ".pt", ".pth", ".ckpt", ".onnx", ".safetensors",
            ".zip", ".jsonl", ".npy", ".npz", ".parquet", ".log",
        }, path
        if path.suffix in {".md", ".csv", ".json", ".py", ".txt"} and path.name != "validate_docs.py":
            text = path_contents(path)
            assert not any(p.search(text) for p in PRIVATE_PATTERNS), path
    figure = ROOT / "images/midogpp-published-figure-1.jpeg"
    credits = path_contents(ROOT / "images/ATTRIBUTION.md")
    assert 'creativecommons.org/licenses/by/4.0/' in credits
    for asset in (figure, ROOT / "images/midogpp-breast-example.png", ROOT / "images/midogpp-melanoma-example.png"):
        assert sha(asset) in credits, asset


if __name__ == "__main__":
    pages, links, embeds, images = check_markdown()
    check_assets(images)
    agg, models, times = check_data()
    print(f"PASS | {pages} Markdown pages, {links} local links, {len(images)} assets ({embeds} embeds)")
    print(f"PASS | {agg} aggregate observations, {models} historical detector rows, {times} timing entries")
    scores, contrasts, gates, ranking, regression = check_completed_ce()
    print(f"PASS | CE: {scores} score rows, {contrasts} paired contrasts, {gates} gates, "
          f"{ranking} source ranking rows, {regression} source regression rows")
