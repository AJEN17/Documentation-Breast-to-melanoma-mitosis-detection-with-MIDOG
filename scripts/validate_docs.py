"""Check public candidate pages, result schemas, links and self-contained figures."""
from pathlib import Path
from urllib.parse import unquote, urlsplit
import csv
import hashlib
import json
import math
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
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
    pages = sorted(ROOT.rglob("*.md"))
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
    for path in ROOT.rglob("*"):
        assert not path.is_symlink(), path
        assert path.suffix not in {".tiff", ".tif", ".pt", ".pth", ".zip", ".jsonl"}, path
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
    print(f"PASS | {agg} aggregate observations, {models} detector rows, {times} timing entries")
