"""The figures that compare the real children with every kind of simulated survey.

``make_results_figures.py`` draws the figures that come straight from the
model fits. This script draws the ones that need the matched simulation
tables in ``reports/tables/`` (steps 15, 18, 23 and 24) or the outcome rates
the site builder writes. Every count comes from
``nsch_subtypes.matched_kinds``, the code the site and the paper's tables use,
so a figure cannot disagree with them. It does no analysis.

Writes to ``reports/figures/results/``::

    separation.png            replication pass rate against two-scale bunching, four groups pulled together step by step (main)
    bunching_by_kind.png      bunching on two and on four scales, every kind, real children marked (main)
    fit_calibration.png       BIC gap of four and of eight groups over four scales, every survey of each generating model (main)
    replication_by_kind.png   each replication test: real score against every kind's 100 surveys (supplement)
    pass_by_mark.png          share of surveys passing all four tests as the pass mark rises (supplement)
    missed_care.png           went without needed care, by group and by number of diagnoses (main)
    missed_care_within.png    the same by number of diagnoses inside each group (supplement)

No figure carries a title inside the image; captions are in the paper.

Usage::

    python scripts/make_paper_figures.py
"""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from _common import REPO, log  # noqa: E402
from nsch_subtypes.matched_kinds import BELL_SWEEP, CHECKS, PASS_MARK, STRICT_MARK, TUNED, Summary, replication_scores, summarize, verdict  # noqa: E402

TABLES = REPO / "reports" / "tables"
OUT = REPO / "reports" / "figures" / "results"
CHECK_TITLES = {
    "held-out years": "Years: 2016-21 groups against 2022-24 groups",
    "2025 forward test": "2025: earlier groups against a 2025 fit",
    "age 6-11 refit": "Ages 6-11 refit against all children",
    "age 12-17 refit": "Ages 12-17 refit against all children",
}
GROUPS_INK = "#1e3a8a"
SCALES_INK = "#2f855a"
INK = "#1c2230"
GROUP_COLORS = ["#969ba8", "#0b78a8", "#6b46c1", "#bf5a2a"]
GROUP_NAMES = ["Fewer reported diagnoses", "Developmental and language", "Mental health and behavior", "Both kinds"]
# Marker and fill for each kind: shape carries identity in grayscale, color only the family.
STYLE = {
    "four_groups": ("s", True),
    "sep_0_9": ("s", False),
    "eight_groups": ("^", False),
    "six_groups": ("D", False),
    "three_scales": ("v", False),
    "two_bells": ("P", True),
    "gap_1_4": ("P", False),
    "smooth_bell": ("o", False),
    "blurred_copy": ("o", True),
}
SHORT = {
    "four_groups": "Four groups as fitted",
    "sep_0_9": "Four groups, 10% closer (matched)",
    "eight_groups": "Eight groups",
    "six_groups": "Six groups",
    "three_scales": "Scales: three scales",
    "two_bells": "Hybrid: two bells",
    "smooth_bell": "Scales: smooth bell",
    "blurred_copy": "Scales: blurred copy",
    "gap_1_4": "Hybrid: two bells, 40% further apart (matched)",
}
SHOWN = list(SHORT)  # the kinds drawn in the by-kind figures, in this order


def color(s: Summary) -> str:
    return GROUPS_INK if s.kind.family == "groups" else SCALES_INK


def jitter(n: int, seed: int) -> np.ndarray:
    return np.random.default_rng(seed).uniform(-0.22, 0.22, n)


def strip(ax, y: float, values, s: Summary, size: float = 14) -> None:
    marker, filled = STYLE[s.kind.key]
    ax.scatter(
        values,
        y + jitter(len(values), 17 + int(y * 10)),
        s=size,
        marker=marker,
        facecolors=color(s) if filled else "none",
        edgecolors=color(s),
        linewidths=0.8,
        alpha=0.7,
        zorder=2,
    )


def shown(rows: list[Summary]) -> list[Summary]:
    by_key = {s.kind.key: s for s in rows}
    return [by_key[k] for k in SHOWN if k in by_key]


def replication_by_kind(real: dict, rows: list[Summary]) -> None:
    kinds = [(s, replication_scores(TABLES, s.kind)) for s in shown(rows)]
    kinds = [(s, r) for s, r in kinds if r is not None]
    fig, axes = plt.subplots(2, 2, figsize=(9.5, 7.0), sharex=True, sharey=True)
    for ax, check in zip(axes.flat, CHECKS, strict=True):
        ax.axvspan(0.15, PASS_MARK, color=INK, alpha=0.05, zorder=0)
        ax.axvline(PASS_MARK, color=INK, linestyle=":", linewidth=1)
        for i, (s, scores) in enumerate(kinds):
            strip(ax, i, scores[check].to_numpy(), s)
        value = real["replication"][check]
        ax.axvline(value, color=INK, linewidth=2.2, zorder=3)
        ax.set_title(CHECK_TITLES[check], fontsize=9.5, loc="left")
        ax.set_xlim(0.3, 1.0)
        ax.set_yticks(range(len(kinds)), [SHORT[s.kind.key] for s, _ in kinds], fontsize=8.5)
        ax.text(value + 0.01, 0.99, f"real {value:.2f}", ha="left", va="top", fontsize=8, color=INK, transform=ax.get_xaxis_transform())
        ax.spines[["top", "right"]].set_visible(False)
    axes[0, 0].set_ylim(len(kinds) - 0.5, -0.9)  # shared axis: first kind at the top, room for the label
    for ax in axes[1]:
        ax.set_xlabel("Adjusted Rand index between the two sortings")
    fig.tight_layout()
    fig.savefig(OUT / "replication_by_kind.png", dpi=300)
    plt.close(fig)


def bunching_by_kind(real: dict, rows: list[Summary]) -> None:
    kinds = shown(rows)
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 4.4), sharey=True)
    for ax, key, value, limit, title in (
        (axes[0], "bunching2", real["bunching2"], 220, "Two scales"),
        (axes[1], "bunching4", real["bunching4"], 440, "Four scales"),
    ):
        for i, s in enumerate(kinds):
            b = getattr(s, key)
            if b is None:
                ax.text(limit * 0.02, i, "not run", va="center", fontsize=8, style="italic", color="#555")
                continue
            strip(ax, i, b["values"], s)
            matches = verdict(b["at_or_above"], b["n"]) == "matches"
            label = f"{b['at_or_above']} of {b['n']}" + (", matches" if matches else "")
            ax.text(limit * 1.01, i, label, va="center", fontsize=8, color=INK, fontweight="bold" if matches else "normal", clip_on=False)
        ax.axvline(value, color=INK, linewidth=2.2, zorder=3)
        ax.text(
            value + limit * 0.01,
            0.99,
            f"real {value:.0f}" if key == "bunching2" else f"real {value:.1f}",
            ha="left",
            va="top",
            fontsize=8,
            transform=ax.get_xaxis_transform(),
        )
        ax.set_xlim(0, limit)
        ax.set_title(title, fontsize=9.5, loc="left")
        ax.text(limit * 1.01, -0.75, "At or above\nthe real score", fontsize=7.5, color="#555", va="bottom", clip_on=False)
        ax.set_xlabel("Bunching score (log-likelihood gain over one bell)")
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_yticks(range(len(kinds)), [SHORT[s.kind.key] for s in kinds], fontsize=8.5)
    axes[0].set_ylim(len(kinds) - 0.5, -0.9)
    fig.tight_layout(w_pad=5)
    fig.savefig(OUT / "bunching_by_kind.png", dpi=300)
    plt.close(fig)


FIT_ROWS = [  # generating model of step 26, label, marker style key (for shape and family color)
    ("groups", "Four groups as fitted", "four_groups"),
    ("tuned", "Four groups, 10% closer", "sep_0_9"),
    ("eight", "Eight groups as fitted", "eight_groups"),
    ("twobells", "Hybrid: two bells", "two_bells"),
    ("bell", "Scales: smooth bell", "smooth_bell"),
]


def fit_calibration_figure() -> None:
    """Every simulated survey's BIC gap (group model minus four scales; positive favors scales), by generating model."""
    tables = {gen: TABLES / f"fit_calibration_{gen}.csv" for gen, _, _ in FIT_ROWS}
    rows = [(gen, label, style) for gen, label, style in FIT_ROWS if tables[gen].exists()]
    if not rows:
        log("   no fit_calibration tables (step 26); skipping fit_calibration.png")
        return
    gaps, real = {}, {}
    for gen, _, _ in rows:
        wide = pd.read_csv(tables[gen]).pivot_table(index=["data", "replicate"], columns="check", values="bic")
        for k, name in ((4, "four"), (8, "eight")):
            gap = wide[f"{k} groups"] - wide["four scales"]
            gaps[(gen, name)] = gap.loc[gen].to_numpy()
            if "real" in gap.index.get_level_values(0):
                real[name] = float(gap.loc["real"].iloc[0])
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.4), sharey=True)
    for ax, name, title in ((axes[0], "four", "Four groups minus four scales"), (axes[1], "eight", "Eight groups minus four scales")):
        for i, (gen, _, style) in enumerate(rows):
            marker, filled = STYLE[style]
            c = GROUPS_INK if style in ("four_groups", "sep_0_9", "eight_groups") else SCALES_INK
            values = gaps[(gen, name)]
            ax.scatter(
                values,
                i + jitter(len(values), 31 + i),
                s=14,
                marker=marker,
                facecolors=c if filled else "none",
                edgecolors=c,
                linewidths=0.8,
                alpha=0.7,
                zorder=2,
            )
        ax.axvline(0, color="#999", linewidth=0.8, zorder=1)
        ax.axvline(real[name], color=INK, linewidth=2.2, zorder=3)
        ax.text(real[name] + 30, 0.99, f"real {real[name]:+,.0f}", ha="left", va="top", fontsize=8, transform=ax.get_xaxis_transform())
        ax.set_xlim(-1000, 2100)
        ax.set_title(title, fontsize=9.5, loc="left")
        ax.set_xlabel("BIC gap (above 0 favors scales)")
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_yticks(range(len(rows)), [label for _, label, _ in rows], fontsize=8.5)
    axes[0].set_ylim(len(rows) - 0.5, -0.9)
    fig.tight_layout(w_pad=3)
    fig.savefig(OUT / "fit_calibration.png", dpi=300)
    plt.close(fig)


def pass_by_mark(real: dict, rows: list[Summary]) -> None:
    marks = np.round(np.arange(0.5, 0.851, 0.01), 2)
    fig, ax = plt.subplots(figsize=(7.5, 4.4))
    real_lowest = min(real["replication"].values())
    for s in shown(rows):
        scores = replication_scores(TABLES, s.kind)
        if scores is None:
            continue
        lowest = scores.min(axis=1).to_numpy()
        share = [100 * (lowest >= m).mean() for m in marks]
        marker, filled = STYLE[s.kind.key]
        ax.plot(
            marks,
            share,
            color=color(s),
            linewidth=1.2,
            marker=marker,
            markersize=4,
            markevery=5,
            markerfacecolor=color(s) if filled else "white",
            label=SHORT[s.kind.key],
        )
    ax.axvline(PASS_MARK, color=INK, linestyle=":", linewidth=1)
    ax.axvline(real_lowest, color=INK, linewidth=2)
    ax.text(PASS_MARK - 0.004, 102, f"pass mark {PASS_MARK}", ha="right", fontsize=8)
    ax.text(real_lowest + 0.004, 102, f"real children's lowest score {real_lowest:.3f}", ha="left", fontsize=8)
    ax.set_xlim(0.5, 0.85)
    ax.set_ylim(-2, 108)
    ax.set_xlabel("Pass mark (adjusted Rand index), applied to all four tests")
    ax.set_ylabel("Surveys passing all four tests (%)")
    ax.legend(fontsize=7.5, frameon=False, loc="lower left")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / "pass_by_mark.png", dpi=300)
    plt.close(fig)


def place(ax, s: Summary, size: float = 42) -> tuple[float, float]:
    """One kind: median two-scale bunching and pass rate, with the bunching range and the 95% interval on the rate."""
    b = s.bunching2
    xm, y = b["median"], 100 * s.passing / s.surveys
    low, high = (100 * v for v in s.pass_interval)
    c = color(s)
    marker, filled = STYLE.get(s.kind.key, ("P", False) if s.kind.key.startswith("gap_") else ("s", True))
    ax.plot([b["low"], b["high"]], [y, y], color=c, linewidth=0.8, alpha=0.45, zorder=1)
    ax.plot([xm, xm], [low, high], color=c, linewidth=0.8, alpha=0.45, zorder=1)
    ax.scatter([xm], [y], s=size, marker=marker, facecolors=c if filled else "white", edgecolors=c, linewidths=1.2, zorder=3)
    return xm, y


def separation(real: dict, rows: list[Summary], bells: list[Summary]) -> None:
    """Replication pass rate against two-scale bunching: four groups pulled toward each other, and the other kinds."""
    fig, ax = plt.subplots(figsize=(8.2, 5.2))
    path = sorted((s for s in rows if s.kind.separation is not None and s.bunching2 and s.surveys), key=lambda s: s.kind.separation)
    points = [(s, *place(ax, s)) for s in path]
    ax.plot([p[1] for p in points], [p[2] for p in points], color=GROUPS_INK, linewidth=1.6, zorder=2)
    for s, xm, y in points:
        label = "1 (as fitted)" if s.kind.separation == 1.0 else f"{s.kind.separation:g}"
        ax.annotate(label, (xm, y), xytext=(-6, 7), textcoords="offset points", ha="right", fontsize=8, color=GROUPS_INK)
    ax.text(
        3,
        101,
        "Squares: four groups pulled toward\neach other; the number is the share\nof their fitted distance kept",
        fontsize=8.5,
        color=GROUPS_INK,
        va="top",
    )
    # The two bells moved apart: the same kind of path for a model without groups, labeled by the gap factor.
    two_bells = next((s for s in rows if s.kind.key == "two_bells"), None)
    bell_path = [s for s in [two_bells, *sorted(bells, key=lambda s: s.kind.gap)] if s is not None and s.bunching2 and s.surveys]
    if len(bell_path) > 1:
        xs = [s.bunching2["median"] for s in bell_path]
        ys = [100 * s.passing / s.surveys for s in bell_path]
        ax.plot(xs, ys, color=SCALES_INK, linewidth=1.2, linestyle="--", zorder=2)
        ax.scatter(xs[1:], ys[1:], s=9, marker="o", color=SCALES_INK, zorder=3)  # sweep settings; the matched one is drawn larger
        tuned = [i for i, s in enumerate(bell_path) if s.kind.gap == 1.4]
        ax.scatter([xs[i] for i in tuned], [ys[i] for i in tuned], s=46, marker="P", facecolors="white", edgecolors=SCALES_INK, linewidths=1.1, zorder=4)
        for s, x, y in zip(bell_path[1:], xs[1:], ys[1:], strict=True):
            if s.kind.gap in (1.4, 2.0):  # label the tuned setting and the far end; the dashed line carries the rest
                ax.annotate(f"two bells \u00d7{s.kind.gap:g}", (x, y), xytext=(6, 5), textcoords="offset points", fontsize=7.5, color=SCALES_INK)
    for s in rows:
        if s.kind.separation is not None or s.bunching2 is None or not s.surveys or s.kind.key == "gap_1_4":
            continue
        xm, y = place(ax, s)
        name = SHORT[s.kind.key].replace("Scales: ", "").replace("Hybrid: ", "")
        name = name[0].upper() + name[1:]
        if s.kind.key == "eight_groups":  # label goes right of the real children's line, with a leader
            ax.annotate(
                name,
                (xm, y),
                xytext=(34, -42),
                textcoords="offset points",
                fontsize=8,
                color=color(s),
                arrowprops={"arrowstyle": "-", "color": color(s), "linewidth": 0.6},
            )
        else:
            offset, side = {"two_bells": ((4, 12), "center"), "six_groups": ((-7, -10), "right")}.get(s.kind.key, ((7, -10), "left"))
            ax.annotate(name, (xm, y), xytext=offset, textcoords="offset points", fontsize=8, color=color(s), ha=side)
    ax.axvline(real["bunching2"], color=INK, linewidth=2, zorder=0)
    ax.text(real["bunching2"] + 3, 2, f"Real children {real['bunching2']:.0f}", fontsize=8.5, color=INK, va="bottom")
    ax.set_xlim(0, 215)
    ax.set_ylim(-3, 104)
    ax.set_xlabel("Bunching score on two scales (median of the simulated surveys; line shows their range)")
    ax.set_ylabel(f"Surveys passing all four replication tests (%, at {PASS_MARK})")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / "separation.png", dpi=300)
    plt.close(fig)


def missed_care() -> None:
    extras = json.loads((REPO / "site" / "static" / "data" / "extras.json").read_text())
    care = extras["outcomes"]["forgone_care"]
    panels = [
        ("By group", [(GROUP_NAMES[i], row, GROUP_COLORS[i]) for i, row in enumerate(care["by_group"])]),
        ("By number of diagnoses", [(row["label"], row, INK) for row in care["by_count"]]),
    ]
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 2.8), sharex=True)
    for ax, (title, items) in zip(axes, panels, strict=True):
        for i, (_, row, c) in enumerate(items):
            ax.plot([row["low"] * 100, row["high"] * 100], [i, i], color=c, linewidth=1.6)
            ax.plot(row["share"] * 100, i, "o", color=c, markersize=6)
            ax.text(row["high"] * 100 + 0.8, i, f"{row['share'] * 100:.1f}%", va="center", fontsize=8.5)
        ax.set_yticks(range(len(items)), [label for label, _, _ in items], fontsize=8.5)
        ax.invert_yaxis()
        ax.set_title(title, fontsize=9.5, loc="left")
        ax.set_xlim(0, 36)
        ax.spines[["top", "right"]].set_visible(False)
    fig.supxlabel("Went without needed health care in the past year (%, weighted, 95% interval)", fontsize=9.5)
    fig.tight_layout()
    fig.savefig(OUT / "missed_care.png", dpi=300)
    plt.close(fig)


def missed_care_within() -> None:
    path = TABLES / "forgone_care_by_group_count.csv"
    if not path.exists():
        log("   forgone_care_by_group_count.csv not found (step 24); skipping missed_care_within.png")
        return
    table = pd.read_csv(path).dropna(subset=["share"])
    bands = ["0 or 1", "2 or 3", "4 or 5", "6 or more"]
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    for g, name in enumerate(GROUP_NAMES):
        rows = table[table["group"] == name].set_index("count").reindex(bands).dropna(subset=["share"])
        x = np.array([bands.index(b) for b in rows.index]) + (g - 1.5) * 0.08
        ax.errorbar(
            x,
            rows["share"] * 100,
            yerr=[(rows["share"] - rows["low"]) * 100, (rows["high"] - rows["share"]) * 100],
            color=GROUP_COLORS[g],
            marker="os^D"[g],
            markersize=5,
            linewidth=1.4,
            capsize=0,
            label=name,
        )
        for xi, n in zip(x, rows["n"], strict=True):
            ax.text(
                bands.index(rows.index[list(x).index(xi)]),
                -2.2 - 2.1 * g,
                f"n = {int(n):,}",
                ha="center",
                va="center",
                fontsize=7.5,
                color=GROUP_COLORS[g] if g else "#5d6270",
            )
    ax.set_xticks(range(len(bands)), [f"{b} diagnoses" for b in bands], fontsize=8.5)
    ax.set_ylabel("Went without needed care (%, weighted)")
    ax.set_ylim(-10, 36)
    ax.set_yticks(range(0, 36, 5))
    ax.axhline(0, color="#b8bcc6", linewidth=0.8)
    ax.legend(fontsize=8, frameon=False, loc="upper left")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / "missed_care_within.png", dpi=300)
    plt.close(fig)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    real, rows = summarize(TABLES)
    _, bells = summarize(TABLES, BELL_SWEEP)
    separation(real, rows, bells)
    bunching_by_kind(real, rows)
    fit_calibration_figure()
    replication_by_kind(real, rows)
    pass_by_mark(real, rows)
    missed_care()
    missed_care_within()
    log(f"wrote the paper figures to {OUT}; tuned separation {TUNED}, stricter mark {STRICT_MARK}")


if __name__ == "__main__":
    main()
