"""The figures that compare the real children with every kind of simulated survey.

``make_results_figures.py`` draws the figures that come straight from the
model fits. This script draws the four that need the matched simulation
tables in ``reports/tables/`` (steps 15 and 18) or the outcome rates the site
builder writes: the four replication tests against every kind of simulated
survey, the two checks side by side, missed care by group and by count, and
the replication pass rate against clumping as four types are pulled toward
each other.
It does no analysis; every value is read from a committed table.

Reads::

    reports/tables/checks_by_k.csv                          the real children's scores (K = 4)
    reports/tables/replication_calibration_*.csv            each kind's replication scores
    reports/tables/lumpiness_*.csv                          each kind's clumping score
    reports/tables/latent_density.csv                       the real children's clumping score
    site/static/data/extras.json                            missed care by group and by count (build_site_extras.py)

Writes to ``reports/figures/results/``::

    replication_by_kind.png   each replication test: real score against every kind's 100 surveys
    two_checks.png            lowest replication score and clumping score, every kind
    separation.png            replication pass rate against clumping, with four types pulled together step by step
    missed_care.png           went without needed care, by group and by number of diagnoses

Usage::

    python scripts/make_paper_figures.py
"""

from __future__ import annotations

import json
from dataclasses import dataclass

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from _common import REPO, log  # noqa: E402

TABLES = REPO / "reports" / "tables"
OUT = REPO / "reports" / "figures" / "results"
PASS_MARK = 0.65
CHECKS = ["held-out years", "2025 forward test", "age 6-11 refit", "age 12-17 refit"]
CHECK_TITLES = {
    "held-out years": "Groups from 2016-21 against groups from 2022-24",
    "2025 forward test": "Groups from 2016-24 against groups from 2025",
    "age 6-11 refit": "Ages 6-11 refit against all children",
    "age 12-17 refit": "Ages 12-17 refit against all children",
}
TYPES = "#1e3a8a"
SCALES = "#2f855a"
INK = "#1c2230"
GROUP_COLORS = ["#969ba8", "#0b78a8", "#6b46c1", "#bf5a2a"]
GROUP_NAMES = ["Fewer reported diagnoses", "Developmental and language", "Mental health and behavior", "Both kinds"]


@dataclass
class Kind:
    """One kind of simulated survey: where its scores are and how it is drawn."""

    label: str
    color: str
    marker: str
    filled: bool
    replication: str | None  # file name and data label, "file.csv:label"
    clumping: str | None


KINDS = [
    Kind("Four types like ours", TYPES, "s", True, "replication_calibration_types4_age-year.csv:", "lumpiness_types_age-year.csv:4 types"),
    Kind("Six overlapping types", TYPES, "D", False, "replication_calibration_types6_age-year.csv:", "lumpiness_types_age-year.csv:6 types"),
    Kind("Eight overlapping types", TYPES, "^", False, "replication_calibration_types8_age-year.csv:", "lumpiness_types_age-year.csv:8 types"),
    Kind("No types: blurred copy of the real spread", SCALES, "o", True, "replication_calibration_blurred4.csv:", "lumpiness_blurred4_2d.csv:"),
    Kind("No types: spread of two bells", SCALES, "P", True, "replication_calibration_mixture4.csv:", "lumpiness_mixture2_2d.csv:"),
    Kind("No types: smooth bell", SCALES, "o", False, "replication_calibration_scales4_age-year.csv:", "lumpiness_scales_age-year.csv:4 scales"),
]


def read(spec: str | None, column: str) -> pd.DataFrame | None:
    """Rows of a table, optionally only those whose ``data`` column has the given label."""
    if spec is None:
        return None
    name, label = spec.split(":")
    path = TABLES / name
    if not path.exists():
        log(f"   {name} not found; leaving that kind out")
        return None
    table = pd.read_csv(path)
    table = table[table["data"] != "real"]  # step 15 tables also carry the real children's scores
    return table[table["data"] == label] if label else table


def replication(kind: Kind) -> pd.DataFrame | None:
    """Scores by replicate (rows) and check (columns)."""
    rows = read(kind.replication, "ari")
    if rows is None:
        return None
    wide = rows.pivot_table(index="replicate", columns="check", values="ari")
    return wide[[c for c in CHECKS if c in wide.columns]]


def clumping(kind: Kind) -> np.ndarray | None:
    rows = read(kind.clumping, "improvement")
    return None if rows is None else rows["improvement"].to_numpy()


def jitter(n: int, seed: int = 0) -> np.ndarray:
    return np.random.default_rng(seed).uniform(-0.22, 0.22, n)


def strip(ax, y: float, values: np.ndarray, kind: Kind, size: float = 16) -> None:
    ax.scatter(
        values,
        y + jitter(len(values), int(y * 10)),
        s=size,
        marker=kind.marker,
        facecolors=kind.color if kind.filled else "none",
        edgecolors=kind.color,
        linewidths=0.8,
        alpha=0.7,
        zorder=2,
    )


def replication_by_kind(real: dict[str, float]) -> None:
    kinds = [(k, replication(k)) for k in KINDS]
    kinds = [(k, r) for k, r in kinds if r is not None]
    fig, axes = plt.subplots(2, 2, figsize=(9.5, 6.6), sharex=True, sharey=True)
    for ax, check in zip(axes.flat, CHECKS, strict=True):
        ax.axvspan(0.3, PASS_MARK, color="#1c2230", alpha=0.05, zorder=0)
        ax.axvline(PASS_MARK, color=INK, linestyle=":", linewidth=1)
        for i, (kind, scores) in enumerate(kinds):
            strip(ax, i, scores[check].to_numpy(), kind)
        ax.axvline(real[check], color=INK, linewidth=2.2, zorder=3)
        ax.set_title(CHECK_TITLES[check], fontsize=9.5, loc="left")
        ax.set_xlim(0.3, 1.0)
        ax.set_yticks(range(len(kinds)), [k.label for k, _ in kinds], fontsize=8.5)
        ax.text(real[check] + 0.01, 0.99, f"real {real[check]:.2f}", ha="left", va="top", fontsize=8, color=INK, transform=ax.get_xaxis_transform())
        ax.spines[["top", "right"]].set_visible(False)
    axes[0, 0].set_ylim(len(kinds) - 0.5, -0.9)  # shared: first kind at the top, room for the label
    for ax in axes[1]:
        ax.set_xlabel("Adjusted Rand index between the two sortings")
    fig.tight_layout()
    fig.savefig(OUT / "replication_by_kind.png", dpi=300)
    plt.close(fig)


def two_checks(real: dict[str, float], real_clumping: float) -> None:
    rows = []
    for kind in KINDS:
        scores = replication(kind)
        lowest = scores.min(axis=1).to_numpy() if scores is not None else None
        rows.append((kind, lowest, clumping(kind)))
    rows.sort(key=lambda r: -np.median(r[2]) if r[2] is not None else 0)
    fig, (left, right) = plt.subplots(1, 2, figsize=(9.5, 4.2), sharey=True, gridspec_kw={"width_ratios": [1, 1.15]})
    for i, (kind, lowest, clump) in enumerate(rows):
        if lowest is not None:
            strip(left, i, lowest, kind)
        else:
            left.text(0.32, i, "not run", va="center", fontsize=8, style="italic", color="#555")
        if clump is not None:
            strip(right, i, clump, kind)
            reach = int((clump >= real_clumping).sum())
            right.text(228, i, f"{reach} of {len(clump)}", va="center", fontsize=8, color=INK)
    lowest_real = min(real[c] for c in CHECKS)
    left.axvspan(0.3, PASS_MARK, color="#1c2230", alpha=0.05)
    left.axvline(PASS_MARK, color=INK, linestyle=":", linewidth=1)
    left.axvline(lowest_real, color=INK, linewidth=2.2)
    right.axvline(real_clumping, color=INK, linewidth=2.2)
    left.set_xlim(0.3, 1.0)
    right.set_xlim(0, 225)
    left.set_yticks(range(len(rows)), [r[0].label for r in rows], fontsize=8.5)
    left.invert_yaxis()
    left.set_xlabel("Replication: lowest of the four tests (ARI)")
    right.set_xlabel("Clumping score (log-likelihood gain over a bell)")
    left.set_title(f"Real children {lowest_real:.2f}", fontsize=9, loc="left")
    right.set_title(f"Real children {real_clumping:.0f}; at right, surveys at or above {real_clumping:.0f}", fontsize=9, loc="left")
    for ax in (left, right):
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / "two_checks.png", dpi=300)
    plt.close(fig)


SEPARATIONS = [0.6, 0.7, 0.8, 0.85, 0.9, 0.925, 0.95]
# Kinds placed beside the separation path, all fitted within age band and era.
SEPARATION_OTHERS = [
    Kind("Six types", TYPES, "D", False, "replication_calibration_types6_age-year.csv:", "lumpiness_types_age-year.csv:6 types"),
    Kind("Eight types", TYPES, "^", False, "replication_calibration_types8_age-year.csv:", "lumpiness_types_age-year.csv:8 types"),
    Kind("Smooth bell", SCALES, "o", False, "replication_calibration_scales4_age-year.csv:", "lumpiness_scales_age-year.csv:4 scales"),
    Kind("Three scales", SCALES, "v", False, "replication_calibration_scales3_age-year.csv:", "lumpiness_scales_age-year.csv:3 scales"),
    Kind("Two bells", SCALES, "P", True, "replication_calibration_mixture4_age-year.csv:", "lumpiness_mixture2_2d_age-year.csv:"),
    Kind("Blurred copy", SCALES, "o", True, "replication_calibration_blurred4_age-year.csv:", "lumpiness_blurred4_2d_age-year.csv:"),
]


def pass_rate(kind: Kind) -> tuple[int, int] | None:
    """Surveys passing all four tests at the pass mark, and the number of surveys."""
    scores = replication(kind)
    if scores is None:
        return None
    return int((scores.min(axis=1) >= PASS_MARK).sum()), len(scores)


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson interval for k of n, as percentages."""
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return 100 * (centre - half), 100 * (centre + half)


def place(ax, kind: Kind, x: np.ndarray, k: int, n: int, size: float = 42) -> tuple[float, float]:
    """One kind: median clumping and pass rate, with the clumping range and a 95% interval on the rate."""
    xm, y = float(np.median(x)), 100 * k / n
    low, high = wilson(k, n)
    ax.plot([x.min(), x.max()], [y, y], color=kind.color, linewidth=0.8, alpha=0.45, zorder=1)
    ax.plot([xm, xm], [low, high], color=kind.color, linewidth=0.8, alpha=0.45, zorder=1)
    ax.scatter([xm], [y], s=size, marker=kind.marker, facecolors=kind.color if kind.filled else "white", edgecolors=kind.color, linewidths=1.2, zorder=3)
    return xm, y


def separation(real_clumping: float) -> None:
    """Replication pass rate against clumping: four types pulled toward each other, and the other kinds."""
    fig, ax = plt.subplots(figsize=(8.2, 5.2))
    path = []
    steps = [(s, f"replication_calibration_types4_age-year_sep{s:g}.csv:", f"lumpiness_types_age-year_sep{s:g}.csv:4 types") for s in SEPARATIONS]
    steps.append((1.0, "replication_calibration_types4_age-year.csv:", "lumpiness_types_age-year.csv:4 types"))
    for s, rep, clump in steps:
        kind = Kind(f"{s:g}", TYPES, "s", True, rep, clump)
        rate, x = pass_rate(kind), clumping(kind)
        if rate is None or x is None:
            continue
        xm, y = place(ax, kind, x, *rate)
        path.append((s, xm, y))
    if path:
        ax.plot([p[1] for p in path], [p[2] for p in path], color=TYPES, linewidth=1.6, zorder=2)
        for s, xm, y in path:
            label = "1 (as fitted)" if s == 1.0 else f"{s:g}"
            ax.annotate(label, (xm, y), xytext=(-6, 7), textcoords="offset points", ha="right", fontsize=8, color=TYPES)
        ax.text(
            3,
            101,
            "Squares: four types pulled toward\neach other; the number is the share\nof their fitted distance kept",
            fontsize=8.5,
            color=TYPES,
            va="top",
        )
    for kind in SEPARATION_OTHERS:
        rate, x = pass_rate(kind), clumping(kind)
        if rate is None or x is None:
            continue
        xm, y = place(ax, kind, x, *rate)
        if kind.label == "Eight types":  # its label goes right of the real children's line, with a leader
            ax.annotate(
                kind.label,
                (xm, y),
                xytext=(32, -14),
                textcoords="offset points",
                fontsize=8,
                color=kind.color,
                arrowprops={"arrowstyle": "-", "color": kind.color, "linewidth": 0.6},
            )
        else:
            ax.annotate(kind.label, (xm, y), xytext=(7, -10), textcoords="offset points", fontsize=8, color=kind.color)
    ax.axvline(real_clumping, color=INK, linewidth=2, zorder=0)
    ax.text(real_clumping + 3, 2, f"Real children {real_clumping:.0f}", fontsize=8.5, color=INK, va="bottom")
    ax.set_xlim(0, 215)
    ax.set_ylim(-3, 104)
    ax.set_xlabel("Clumping score on two scales (median of the simulated surveys; line shows their range)")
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
        for i, (_, row, color) in enumerate(items):
            ax.plot([row["low"] * 100, row["high"] * 100], [i, i], color=color, linewidth=1.6)
            ax.plot(row["share"] * 100, i, "o", color=color, markersize=6)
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


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    checks = pd.read_csv(TABLES / "checks_by_k.csv").set_index("K").loc[4]
    real = {c: float(checks[c]) for c in CHECKS}
    density = pd.read_csv(TABLES / "latent_density.csv")
    real_clumping = float(density.loc[density["data"] == "real", "improvement"].iloc[0])
    replication_by_kind(real)
    two_checks(real, real_clumping)
    missed_care()
    separation(real_clumping)
    log(f"wrote replication_by_kind.png, two_checks.png, missed_care.png and separation.png to {OUT}")


if __name__ == "__main__":
    main()
