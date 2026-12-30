"""Rebuild CPU-only figures from the public aggregate CSV files."""
from pathlib import Path
import csv
import html
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "images"
NAVY, TEAL, BLUE, VIOLET, OCHRE = "#17283a", "#087f79", "#3462a5", "#8153a1", "#a95b26"
SLATE, MUTED, PAPER, GRID = "#4b6479", "#506579", "#ffffff", "#dbe5ed"
COLORS = [TEAL, BLUE, VIOLET, OCHRE, "#4a7285", "#957932"]

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "text.color": NAVY,
    "axes.labelcolor": NAVY, "axes.titlecolor": NAVY, "axes.spines.top": False,
    "axes.spines.right": False, "axes.edgecolor": GRID, "xtick.color": SLATE,
    "ytick.color": SLATE, "axes.axisbelow": True, "svg.fonttype": "path",
    "svg.hashsalt": "midog-public-research",
})


def read(name):
    with (ROOT / "results" / name).open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def figure(title, note, panels=1, height=2.8):
    fig, axes = plt.subplots(1, panels, figsize=(10.7, height), squeeze=False)
    fig.patch.set_facecolor(PAPER)
    fig.suptitle(title, x=.06, y=.97, ha="left", fontsize=19, fontweight="bold")
    fig.text(.06, .97 - 27 / (72 * height), note, color=MUTED, fontsize=10, va="top")
    fig.subplots_adjust(top=.74, bottom=.17, left=.1, right=.96, wspace=.37)
    return fig, axes[0]


def save(fig, name, *, trim_whitespace=False):
    path = OUT / f"{name}.svg"
    fig.savefig(path, format="svg", metadata={"Date": None})
    if trim_whitespace:
        lines = path.read_text(encoding="utf-8").splitlines()
        path.write_text("\n".join(line.rstrip() for line in lines) + "\n", encoding="utf-8")
    plt.close(fig)


def bars(ax, labels, values, xlabel, colors=None, digits=2):
    pos = range(len(labels))
    ax.barh(pos, values, color=colors or TEAL, height=.58)
    ax.set_yticks(pos, labels)
    ax.invert_yaxis()
    ax.grid(axis="x", color=GRID)
    ax.set_xlabel(xlabel)
    extent = max(max(values), 0) - min(min(values), 0) or 1
    ax.set_xlim(min(min(values), 0) - (.22 * extent if min(values) < 0 else 0), max(max(values), 0) + .23 * extent)
    ax.xaxis.set_major_locator(MaxNLocator(5))
    for y, value in enumerate(values):
        ax.annotate(f"{value:.{digits}f}", (value, y), xytext=(5 if value >= 0 else -5, 0),
                    textcoords="offset points", ha="left" if value >= 0 else "right", va="center", fontsize=8.5)


def horizontal_chart(title, note, rows, keys, units, name, positions=None, height=3.8):
    fig, axes = figure(title, note, len(keys), height)
    labels = positions if positions is not None else [row["technique"] for row in rows]
    left = max(.10, min(.23, .035 + .008 * max(map(len, labels))))
    fig.subplots_adjust(left=left)
    for i, (ax, key, label) in enumerate(zip(axes, keys, units, strict=True)):
        colors = [COLORS[n % len(COLORS)] for n in range(len(rows))]
        digits = 3 if key in ("point_AP", "F1", "precision", "recall") else (0 if key == "updates" else 2)
        bars(ax, labels if i == 0 else [""] * len(labels), [float(row[key]) for row in rows],
             label, colors, digits=digits)
    save(fig, name)


def chart_detectors(det):
    cv = [r for r in det if r["panel"] == "CV-fold"]
    fig, axes = figure("Source detector across five held-out folds",
                       "Same 30 XR breast specimens overall. Expansion also changed optimizer exposure.", 2, 3.8)
    for ax, key, label in zip(axes, ("point_AP", "count_MAE"), ("Ranked point AP", "Count MAE per ROI"), strict=True):
        for i, version in enumerate(("V2.1", "V2.2")):
            rows = [r for r in cv if r["version"] == version]
            ax.plot(range(5), [float(r[key]) for r in rows], marker="o", lw=2, color=COLORS[i], label=version)
        ax.set(xticks=range(5), xlabel="Held-out fold", ylabel=label)
        ax.grid(color=GRID)
        ax.legend(frameon=False, loc="best")
    save(fig, "source-cross-validation")
    horizontal_chart("Source checkpoint assessment", "Six previously examined XR breast ROIs. Operating cutoffs differ.",
        [r for r in det if r["panel"] == "Breast"], ("point_AP", "F1", "count_MAE"),
        ("Ranked point AP", "Operating F1", "Count MAE per ROI"), "source-assessment", height=3.2)
    early = [r for r in det if r["panel"] == "Early E"]
    horizontal_chart("Early melanoma transfer and adaptation", "E development cohort, strict score >0.150. Two paired adaptation seeds.",
        early, ("point_AP", "F1", "count_MAE"), ("Ranked point AP", "Operating F1", "Count MAE per ROI"),
        "early-transfer", ["V2.4 baseline", "Source · 42", "Random · 42", "Source · 43", "Random · 43"])
    g = [r for r in det if r["panel"] == "G/H"]
    labels = [r["row_id"].replace("_", " ") for r in g]
    horizontal_chart("Source continuation led the G/H ranking", "E development cohort · seed 42 · weight 1.0 or 0.5 as named.",
        g, ("point_AP", "F1", "count_MAE"), ("Ranked point AP", "Operating F1", "Count MAE per ROI"), "pilot-ranking", labels)
    horizontal_chart("Precision, recall and false positives differ", "Same G/H E predictions at Z’s strict score >0.575 operating point.",
        g, ("precision", "recall", "FP_per_mm2"), ("Precision", "Recall", "False positives / mm²"), "pilot-operating", labels)
    horizontal_chart("Counting bias has a direction", "Same G/H predictions and strict cutoff. Negative values indicate undercounting.",
        g, ("count_bias",), ("Mean predicted minus reference count per ROI",), "pilot-bias", labels)
    verifier = [r for r in det if r["panel"] == "Verifier"]
    horizontal_chart("Hard-negative verifier gains changed with seed", "Same frozen Z proposals on E. The frozen Z cutoff was used for operating counts.",
        verifier, ("point_AP", "count_MAE"), ("Ranked point AP", "Count MAE per ROI"), "verifier-seeds",
        [r["row_id"] for r in verifier])
    for panel, title, cohort, file in [
        ("Background E", "Background-loss correction on melanoma", "E development cohort", "background-melanoma"),
        ("Background breast", "Background-loss correction on breast", "Six previously examined breast ROIs", "background-breast")]:
        rows = [r for r in det if r["panel"] == panel]
        horizontal_chart(title, cohort + " · 500 detector updates per arm · strict score >0.575.",
            rows, ("point_AP", "F1", "count_MAE"), ("Ranked point AP", "Operating F1", "Count MAE per ROI"),
            file, [r["technique"] + " · " + r["seed"] for r in rows])


def chart_acquisition(agg):
    groups = ("operating_density", "diagnostic_density", "uncertainty", "random", "ridge_C", "count_oracle")
    def number(panel, metric):
        return next(float(r["value"]) for r in agg if r["experiment"] == "V2.3B"
                    and r["panel"] == panel and r["metric"] == metric)
    fig, ax = figure("Ridge captured more errors in the pooled simulation",
                    "Thirty breast OOF ROIs at the same reviewed area. The across-specimen gate still failed.", height=4.1)
    bars(ax[0], ["Operating density", "Diagnostic density", "Uncertainty", "Random mean", "Ridge", "Oracle"],
         [number("primary " + name, "C") for name in groups], "Captured net count-error units out of 154",
         [BLUE, SLATE, VIOLET, SLATE, TEAL, OCHRE], digits=1)
    fig.subplots_adjust(left=.20)
    save(fig, "region-error-capture")
    rows = [r for r in agg if r["experiment"] == "V3.0" and r["metric"] == "exact_mse"]
    lookup = {r["panel"]: float(r["value"]) for r in rows}
    order = ["raw_z", "count_disagreement", "spatial_disagreement", "density", "uniform", "score_uncertainty", "uniform_direct"]
    fig, ax = figure("Spatial disagreement missed the count-audit gate",
                    "Retrospective E result on complete-cell support. Raw Z used no audit.", height=4.4)
    bars(ax[0], ["Raw Z", "Count disagreement", "Spatial disagreement", "Density",
                 "Uniform residual", "Score uncertainty", "Uniform direct"], [lookup[k] for k in order],
         "Mean squared count error", [SLATE, BLUE, TEAL, VIOLET, BLUE, VIOLET, OCHRE])
    fig.subplots_adjust(left=.21)
    save(fig, "spatial-audit")


def chart_sweep(grid):
    fig, ax = figure("Retrospective threshold trade-offs",
                    "Same E predictions swept after evaluation. This is diagnostic evidence.", height=4.2)
    groups = list(dict.fromkeys(row["model"] for row in grid))
    for j, name in enumerate(groups):
        rows = [r for r in grid if r["model"] == name]
        x = [float(row["threshold"]) for row in rows]
        y = [float(row["pooled_F1"]) for row in rows]
        ax[0].plot(x, y, lw=2, color=COLORS[j], label=name.replace("_", " "))
    ax[0].axvline(.150, color=SLATE, lw=1, ls="--", label="Archived >0.150")
    ax[0].set(xlabel="Strict confidence threshold", ylabel="Pooled F1")
    ax[0].grid(color=GRID)
    ax[0].legend(frameon=False, fontsize=8, ncol=2, loc="best")
    save(fig, "threshold-sweep")


def chart_loss(rows):
    fig, axes = figure("How the logged losses changed during adaptation",
                      "Medians in windows of 25 updates. Training loss is separate from held-out performance.", 2, 4)
    groups = list(dict.fromkeys(row["arm"] for row in rows))
    for ax, loss in zip(axes, ("source_loss", "target_loss"), strict=True):
        for i, arm in enumerate(groups):
            ii = [r for r in rows if r["arm"] == arm and r["component"] == loss]
            if ii:
                ax.plot([int(r["end_update"]) for r in ii], [float(r["median_loss"]) for r in ii],
                        label=arm, color=COLORS[i], lw=1.8)
        ax.set(xlabel="Optimizer update", ylabel=loss.replace("_", " ").capitalize())
        ax.grid(color=GRID)
        ax.legend(frameon=False, loc="upper right", fontsize=8)
    save(fig, "training-loss")


def chart_ce_loss(rows):
    fig, axes = figure("Training the auxiliary breast detector",
                       "Seed 42 · 84 training specimens · medians in consecutive 90-update windows.", 2, 4.2)
    for axis, field, label, color in zip(
        axes, ("classification", "regression"), ("Classification loss", "Box regression loss"),
        (TEAL, BLUE), strict=True
    ):
        bins = [row for row in rows if row["source_id"] == "ce_train" and row["component"] == field]
        axis.plot([int(row["end_update"]) for row in bins], [float(row["median_loss"]) for row in bins],
                  color=color, linewidth=2)
        axis.set(xlabel="Optimizer update", ylabel=label)
        axis.grid(color=GRID)
    save(fig, "ce-training-loss")


def chart_compute(times):
    order = ["day2", "day2b", "A", "B", "C", "B_half", "C_half", "v31", "v32"]
    idx = {row["display_id"]: row for row in times if row["display_id"]}
    fig, axes = figure("Measured Mac time depends on the workload",
                       "Optimizer-step sums and whole processes are labeled by the bar key.", 2, 5.0)
    selected = [idx[k] for k in order]
    timed = [float(row["seconds"]) / 60 for row in selected]
    colors = [TEAL if row["timing_basis"] == "MEASURED_SUM" else BLUE for row in selected]
    labels = ["Day 2", "Day 2B", "G A", "G B", "G C", "H B half", "H C half", "V3.1A series", "V3.2 series"]
    bars(axes[0], labels, timed, "Minutes", colors, 1)
    long_runs = [idx[key] for key in ("v28_total", "ce_auxiliary")]
    bars(axes[1], ["V2.8 full source run", "CE auxiliary fit"], [float(row["seconds"]) / 3600 for row in long_runs],
         "Hours", [BLUE, BLUE], 2)
    axes[1].set_ylim(1.65, -.65)
    fig.text(.09, .048, "Teal  Logged steps     Blue  Recorded process or cumulative interval",
             color=MUTED, fontsize=9)
    fig.subplots_adjust(left=.16, wspace=.59)
    save(fig, "training-duration")
    rows = [idx[x] for x in ("day2", "day2b", "A", "ce_auxiliary", "v28_total")]
    horizontal_chart("Update counts describe different workloads",
                     "V2.8 includes all training through epoch 200. The originally selected Z was at update 6,840.",
                     rows, ("updates",), ("Optimizer updates",), "training-updates",
                     ["Day 2", "Day 2B additional", "V2.9G A", "CE auxiliary fit", "V2.8 full"])


def chart_ce_source_ranking(rows):
    fig, (ax,) = figure("How much breast count error did each policy capture?",
                       "Same 484-region budget on 18 breast holdouts · 174 error units in total.", height=4.4)
    colors = [TEAL if row["policy"] == "Frozen Ridge" else SLATE if row["policy"] == "Label-aware oracle"
              else BLUE for row in rows]
    bars(ax, [row["policy"] for row in rows], [float(row["captured_error_units"]) for row in rows],
         "Captured absolute count-error units", colors, digits=0)
    random = next(row for row in rows if row["policy"] == "Random selection mean")
    random_y = rows.index(random)
    ax.texts[random_y].set_text(f'{float(random["captured_error_units"]):.3f} (1,000-draw mean)')
    ax.set_xlim(0, 184)
    ax.set_xticks([0, 40, 80, 120, 160, 174])
    fig.subplots_adjust(left=.26, bottom=.18, top=.79)
    fig.text(.06, .045, "The label-aware oracle used the references and gives an upper bound.",
             color=MUTED, fontsize=9)
    save(fig, "ce-breast-ranking", trim_whitespace=True)


def chart_ce_melanoma_effects(rows):
    fig, axes = figure("What changed with count-error-guided selection?",
                       "Two-seed means on ten melanoma E development regions · dots with paired 95% intervals.",
                       panels=2, height=3.6)
    controls = ["Z", "A", "B", "C"]
    labels = ["Frozen Z", "Source-only A", "Random B", "Density C"]
    means = {(row["comparison"], row["metric"]): row for row in rows if row["seed_or_mean"] == "mean"}
    panels = [("point_AP", "Difference in point AP (higher is better)", TEAL),
              ("count_MAE", "Difference in count MAE (lower is better)", BLUE)]
    for ax, (metric, xlabel, color) in zip(axes, panels, strict=True):
        for y, control in enumerate(controls):
            row = means[f"CE-{control}", metric]
            low, high = (float(row[key]) for key in ("paired_95_low", "paired_95_high"))
            ax.hlines(y, low, high, color=color, linewidth=1.6)
            ax.plot(float(row["delta_CE_minus_control"]), y, "o", color=color, markersize=6)
        ax.set_yticks(range(len(labels)), labels)
        ax.invert_yaxis()
        ax.set_xlabel(xlabel)
        ax.axvline(0, color=SLATE, linestyle="--", linewidth=1)
        ax.grid(axis="x", color=GRID)
        ax.xaxis.set_major_locator(MaxNLocator(5))
    fig.subplots_adjust(left=.17, right=.97, bottom=.23, wspace=.49)
    fig.text(.06, .05, "Differences are CE minus the comparator. The density AP gain of +0.0235 missed its +0.030 margin.",
             color=MUTED, fontsize=9)
    save(fig, "ce-melanoma-effects", trim_whitespace=True)


def chart_memory(rows):
    fig, axes = figure("Memory observed in archived source workloads",
                       "Peak MPS driver allocation, converted from measured bytes. Total system memory is a separate quantity.",
                       height=3.7)
    bars(axes[0], [r["scope"] for r in rows], [int(r["bytes"])/2**30 for r in rows], "GiB", [BLUE]*len(rows),2)
    fig.subplots_adjust(left=.22)
    save(fig,"memory")


def card_diagram(name, title, subtitle, cards, *, sequential=True):
    """Render a left-to-right vector explanation with a readable two-row fallback."""
    esc=html.escape
    n=len(cards); width=1080; gridcols=4 if n==4 else 3
    rows=(n+gridcols-1)//gridcols
    h=128+rows*132; xgap=20; marg=34
    w=(width-2*marg-(gridcols-1)*xgap)/gridcols
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{h}" viewBox="0 0 {width} {h}" role="img">',
        f'<title>{esc(title)}</title><desc>{esc(subtitle+" "+" ".join(a+" "+ " ".join(b) for a,b in cards))}</desc>',
        f'<rect width="{width}" height="{h}" rx="18" fill="#f0f6fa"/>',
        f'<path d="M 34 34 L 94 34" stroke="{TEAL}" stroke-width="5" stroke-linecap="round"/>',
        f'<text x="34" y="75" fill="{NAVY}" font-family="system-ui,sans-serif" font-size="31" font-weight="700">{esc(title)}</text>',
        f'<text x="34" y="104" fill="{MUTED}" font-family="system-ui,sans-serif" font-size="16">{esc(subtitle)}</text>']
    for i,(label,lines) in enumerate(cards):
        r,c=divmod(i,gridcols);x=marg+c*(w+xgap); y=125+r*132
        accent=COLORS[i%len(COLORS)]
        wrap_at = 29 if gridcols == 4 else 42
        if any(len(line) > wrap_at for line in lines):
            lines = textwrap.wrap(" ".join(lines), width=wrap_at)
        assert len(lines) <= 3, (name, label, lines)
        svg += [f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="107" rx="12" fill="white" stroke="{GRID}"/>',
                f'<rect x="{x+14:.1f}" y="{y+14}" width="29" height="24" rx="5" fill="{accent}"/>',
                f'<text x="{x+28.5:.1f}" y="{y+31}" text-anchor="middle" fill="white" font-family="system-ui,sans-serif" font-size="14" font-weight="700">{i+1}</text>',
                f'<text x="{x+52:.1f}" y="{y+31}" fill="{NAVY}" font-family="system-ui,sans-serif" font-size="17" font-weight="700">{esc(label)}</text>']
        for j,line in enumerate(lines):
            svg.append(f'<text x="{x+15:.1f}" y="{y+58+j*18}" fill="{MUTED}" font-family="system-ui,sans-serif" font-size="14">{esc(line)}</text>')
        if sequential and i < n - 1 and c < gridcols - 1:
            right=x+w
            svg.append(f'<path d="M{right+3:.1f} {y+54} h13 m-6 -5 l6 5 l-6 5" fill="none" stroke="{SLATE}" stroke-width="1.5"/>')
    svg.append('</svg>')
    (OUT/f"{name}.svg").write_text('\n'.join(svg)+'\n',encoding="utf-8")


def controlled_design():
    boxes = [
        (35, 145, 232, 145, "V2.8 Z", ("Frozen source checkpoint", "Common start for A, B and C")),
        (346, 113, 340, 65, "A · source only", ("Six breast crops per update",)),
        (346, 190, 340, 65, "B · random acquisition", ("Matched breast crops + random P crops",)),
        (346, 267, 340, 65, "C · density acquisition", ("Matched breast crops + density P crops",)),
        (768, 145, 277, 145, "Melanoma E", ("Common scoring for all four", "Compare C with B and A", "Check FP and count error")),
    ]
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="420" viewBox="0 0 1080 420" role="img">',
        '<title>V2.9G compared three continuations from the same starting detector</title>',
        '<desc>Frozen Z also goes to evaluation. A, B and C have 500 updates. B and C have equal reviewed area.</desc>',
        '<rect width="1080" height="420" rx="18" fill="#f0f6fa"/>',
        f'<text x="35" y="52" fill="{NAVY}" font-family="system-ui" font-size="31" font-weight="700">One starting detector, three matched continuations</text>',
        f'<text x="35" y="80" fill="{MUTED}" font-family="system-ui" font-size="16">V2.9G · 500 updates for A, B and C · equal reviewed area for B and C</text>',
        f'<path d="M267 218 H306 M306 145 V299 M686 145 H727 V299 M686 222 H727 M686 299 H727" fill="none" stroke="{SLATE}" stroke-width="2"/>',
        f'<path d="M306 145 H342 M306 222 H342 M306 299 H342 M727 218 H764" fill="none" stroke="{SLATE}" stroke-width="2"/>',
        f'<path d="M337 140 l5 5 -5 5 M337 217 l5 5 -5 5 M337 294 l5 5 -5 5 M759 213 l5 5 -5 5" fill="none" stroke="{SLATE}" stroke-width="2"/>',
        f'<path d="M151 290 V374 H906 V294 m-5 5 l5 -5 l5 5" fill="none" stroke="{SLATE}" stroke-width="2"/>',
        f'<text x="530" y="402" text-anchor="middle" fill="{MUTED}" font-family="system-ui" font-size="15">Frozen Z baseline goes directly to scoring</text>',
    ]
    for index, (x, y, w, h, label, details) in enumerate(boxes):
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="white" stroke="{GRID}"/>')
        svg.append(f'<rect x="{x + 14}" y="{y + 14}" width="4" height="{h - 28}" rx="2" fill="{COLORS[index]}"/>')
        svg.append(f'<text x="{x + 29}" y="{y + 26}" fill="{NAVY}" font-family="system-ui" font-size="18" font-weight="700">{html.escape(label)}</text>')
        for line_index, detail in enumerate(details):
            svg.append(f'<text x="{x + 29}" y="{y + 49 + 21 * line_index}" fill="{MUTED}" font-family="system-ui" font-size="15">{html.escape(detail)}</text>')
    svg.append("</svg>")
    (OUT / "controlled-design.svg").write_text("\n".join(svg) + "\n", encoding="utf-8")


def diagrams():
    card_diagram("workflow","From breast training to melanoma evaluation",
                 "A detector learns on breast tissue. The study measures transfer on a separate development role.",[
        ("Train",["Breast images and reviewed labels","fit the source detector."]),
        ("Select",["Label-free predictions rank P regions","under a fixed area budget."]),
        ("Adapt",["Reveal only reviewed P cells.","Compare with source continuation."]),
        ("Evaluate",["Score E after image-only export.","Keep reserved roles closed."])])
    card_diagram("retinanet","How RetinaNet produces a mitosis candidate",
                 "Conceptual architecture · the diagrams contain no tissue imagery or model outputs.",[
        ("Tile the ROI",["Overlapping image tiles preserve","local detail at native resolution."]),
        ("Extract features",["A ResNet backbone and feature","pyramid describe several scales."]),
        ("Score and locate",["Detection heads estimate confidence","and refine candidate boxes."]),
        ("Merge the tiles",["Map centers back into the ROI.","Suppress nearby duplicates."])])
    card_diagram("domain-adaptation","Why use a source-only continuation control?",
                 "A, B and C share the source schedule and the frozen V2.8 Z initialization.",[
        ("Source: breast",["Source examples inform all arms.","Evaluate Z as the frozen baseline."]),
        ("Target: melanoma",["B and C receive reviewed P crops.","A receives the matched source crops."]),
        ("Same E evaluation",["Use identical scoring for each arm.","Separate ranking from counting."])])
    card_diagram("region-selection","Three ways to spend the same review area",
                 "The target pool is scored without its reference labels.",[
        ("Random",["Sample the fixed number of cells","with a committed random draw."]),
        ("Density",["Prioritize cells with high masses","of model confidence."]),
        ("Predicted error",["Rank cells by a frozen estimate","of absolute count discrepancy."])], sequential=False)
    controlled_design()
    card_diagram("ce-workflow","V2.9G-CE from breast source to melanoma scoring",
                 "The full experiment completed. The scientific advancement criteria stayed fixed.",[
        ("Auxiliary breast fit",["Fitted on 84 specimens.","Verified 18 holdout exports."]),
        ("Source ranking",["Froze the 11-feature Ridge fit.","Source usefulness gate failed."]),
        ("Label-free replay",["Replayed all 12 Z supports.","Predictive transfer unverified."]),
        ("Commit CE regions",["Selected 348 regions before review.","Matched the B/C physical area."]),
        ("Matched training",["Completed the two-seed design.","Used 500 updates per fit."]),
        ("Score and report",["Scored nine models on the same E set.","Scientific advancement failed."])])
    card_diagram("score-workflow","Training, export and evaluation are separate",
                 "Point AP uses the ranked list. Operating metrics use a named cutoff.",[
        ("Fit",["Train the detector and verify","its selected or terminal state."]),
        ("Export",["Generate image-only predictions.","Verify coverage and identities."]),
        ("Score",["Open only approved references.","Use physical point matching."]),
        ("Decide",["Keep accuracy, detection burden","and count error separate."])])
    card_diagram("timeline","The research journey in six chapters",
                 "Completed executions and scientific advancement are tracked separately.",[
        ("Initial baselines",["Day 1–3 and V2.1/V2.2","Established the source baselines."]),
        ("Region selection",["V2.3A/B and V2.4","Measured capture and transfer."]),
        ("Improved detector",["V2.7 and V2.8","Adopted the reference-aligned Z."]),
        ("Adaptation",["V2.5, V2.6 and V2.9G/H","Compared controls and policies."]),
        ("Later investigations",["V3.0–V3.2, A1, P support","Preserved limited and negative results."]),
        ("Completed CE",["V2.9G-CE · nine-model E score","Density AP gain missed the gate."])])


if __name__ == "__main__":
    chart_detectors(read("detectors.csv"))
    chart_acquisition(read("aggregates.csv"))
    chart_sweep(read("operating-sweep.csv"))
    loss_rows = read("training-curves.csv")
    chart_loss(loss_rows)
    chart_ce_loss(loss_rows)
    chart_compute(read("training-times.csv"))
    chart_ce_source_ranking(read("ce-source-ranking.csv"))
    chart_ce_melanoma_effects(read("ce-contrasts.csv"))
    chart_memory(read("resources.csv"))
    diagrams()
