"""Figures for the final talk (December 4, 2026), drawn at slide size.

Every figure is drawn at the inches it fills on a 10 x 5.625 inch slide, so a font size here
is the size the audience sees. Colors and type follow the site: IBM Plex Sans, the site's
off-white, navy for models with groups, green for models without, ink for the real children
and the four group colors. Every number comes from the site's data files, which the analysis
scripts write.

    python scripts/make_talk_figures.py --fonts path/to/ttf/folder --out docs/talk
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "site" / "static" / "data"

BG = "#f4f6f8"
INK = "#1c2230"
INK2 = "#4c5566"
RULE = "#d3d9e0"
FAINT = "#c3c9d2"
NAVY = "#1e3a8a"
GREEN = "#2f855a"
# The site's four group colors, with the gray darkened a step so it holds up on a projector.
GROUP_COLORS = ["#80868f", "#0b78a8", "#6b46c1", "#bf5a2a"]
# Two bells puts one small hump on the scales, so its marks are filled where other no-group marks are hollow.
HUMP = {"two_bells", "gap_1_4", "twobells"}
DPI = 250

TICK = 14
LABEL = 16
BIG = 18


def load(name: str) -> dict:
    return json.loads((DATA / name).read_text())


def setup_fonts(folder: Path | None) -> None:
    if folder:
        for ttf in sorted(folder.glob("*.ttf")):
            font_manager.fontManager.addfont(str(ttf))
    plt.rcParams.update(
        {
            "font.family": ["IBM Plex Sans", "DejaVu Sans"],
            "font.size": LABEL,
            "axes.facecolor": BG,
            "figure.facecolor": BG,
            "savefig.facecolor": BG,
            "axes.edgecolor": INK2,
            "axes.labelcolor": INK,
            "text.color": INK,
            "xtick.color": INK2,
            "ytick.color": INK2,
            "xtick.labelsize": TICK,
            "ytick.labelsize": TICK,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.unicode_minus": True,
        }
    )


def signed(v: float) -> str:
    r = round(v)
    return f"{'+' if r > 0 else '−' if r < 0 else ''}{abs(r):,}"


def save(fig, out: Path, name: str) -> None:
    fig.savefig(out / f"{name}.png", dpi=DPI)
    plt.close(fig)
    print("wrote", out / f"{name}.png")


# ---------------------------------------------------------------- slide 2: the 2025 study


def litman(out: Path) -> None:
    """The steps of the 2025 SPARK study, with replication picked out."""
    steps = [
        ("5,392 children\nin SPARK,\n239 measures", False),
        ("Four classes\nfrom a mixture\nmodel", False),
        ("Found again\nin a second\ncohort", True),
        ("Linked to\ndifferent genetic\nsignals", False),
    ]
    fig = plt.figure(figsize=(8.88, 2.1))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 8.88)
    ax.set_ylim(0, 2.1)
    ax.axis("off")
    xs = [0.25 + i * 2.2 for i in range(len(steps))]
    y = 1.6
    ax.plot([xs[0], xs[-1]], [y, y], color=RULE, lw=2.5, zorder=1)
    for x, (text, key) in zip(xs, steps, strict=True):
        ax.scatter([x], [y], s=300 if key else 130, color=INK if key else FAINT, zorder=2, edgecolor=BG, linewidth=2)
        ax.text(
            x - 0.1,
            y - 0.38,
            text,
            ha="left",
            va="top",
            fontsize=17 if key else 15,
            color=INK if key else INK2,
            fontweight="bold" if key else "normal",
            linespacing=1.3,
        )
    save(fig, out, "02_litman")


# ---------------------------------------------------------------- slides 3 and 4: the answers and the map

SHORT = {
    "adhd": "ADHD",
    "anxiety": "Anxiety",
    "depression": "Depression",
    "behavior": "Behavior problems",
    "dev_delay": "Developmental delay",
    "intellectual": "Intellectual disability",
    "speech": "Speech or language disorder",
    "learning": "Learning disability",
    "tourette": "Tourette syndrome",
    "asthma": "Asthma",
    "epilepsy": "Epilepsy",
    "headache": "Headaches",
    "heart": "Heart condition",
    "cerebral_palsy": "Cerebral palsy",
    "blood": "Blood disorder",
    "down_syndrome": "Down syndrome",
    "deafness": "Hearing problems",
    "blindness": "Vision problems",
}
EXAMPLE = {"adhd", "anxiety"}
CORNER = ["fewer reported\ndiagnoses", "developmental\nand language", "mental health\nand behavior", "both"]


def answers(out: Path) -> None:
    """The 18 diagnoses as the site lists them, one child's answers marked, with how common each is."""
    columns = [
        ("Mental health and behavior", ["adhd", "anxiety", "depression", "behavior"]),
        ("Developmental and language", ["dev_delay", "intellectual", "speech", "learning"]),
        ("Other conditions", ["tourette", "asthma", "epilepsy", "headache", "heart"]),
        ("", ["cerebral_palsy", "blood", "down_syndrome", "deafness", "blindness"]),
    ]
    fig = plt.figure(figsize=(8.88, 2.05))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 8.88)
    ax.set_ylim(2.05, 0)
    ax.axis("off")
    xs = [0.05, 2.4, 5.1, 7.1]
    for x, (head, flags) in zip(xs, columns, strict=True):
        ax.text(x, 0.12, head, fontsize=13, color=INK2, va="center")
        for j, f in enumerate(flags):
            y = 0.5 + j * 0.33
            on = f in EXAMPLE
            if on:
                ax.scatter([x + 0.07], [y], s=60, color=INK)
            else:
                ax.plot([x + 0.01, x + 0.13], [y, y], color=FAINT, lw=1.6)
            ax.text(x + 0.24, y, SHORT[f], fontsize=13, va="center", color=INK if on else INK2, fontweight="bold" if on else "normal")
    save(fig, out, "03_answers")


def flags(out: Path) -> None:
    """The analysis table after cleaning: how many of the 8,891 children have each of the 18 flags."""
    conditions = sorted(load("model.json")["conditions"], key=lambda c: -c["prevalence"])
    fig = plt.figure(figsize=(5.7, 3.8))
    ax = fig.add_axes([0.47, 0.02, 0.45, 0.9])
    ys = range(len(conditions))
    shares = [100 * c["prevalence"] for c in conditions]
    ax.barh(ys, shares, height=0.62, color=INK)
    for y, c, share in zip(ys, conditions, shares, strict=True):
        ax.text(-2.5, y, SHORT[c["flag"]], ha="right", va="center", fontsize=12.5, color=INK)
        ax.text(share + 1.5, y, f"{round(share)}%", ha="left", va="center", fontsize=12.5, color=INK2)
    ax.set_ylim(len(conditions) - 0.4, -0.6)
    ax.set_xlim(0, 62)
    ax.axis("off")
    fig.text(0.47, 0.955, "Share of the 8,891 children", fontsize=13, color=INK2, va="center")
    save(fig, out, "03_flags")


def child_map(out: Path, rings: bool = True) -> None:
    """Every child on the two scales, colored by group as on the site; ringed, ADHD and anxiety only."""
    ch = load("children.json")
    pr = load("profiles.json")
    model = load("model.json")
    target = "".join("1" if c["flag"] in EXAMPLE else "0" for c in model["conditions"])
    fig = plt.figure(figsize=(4.1, 3.85))
    ax = fig.add_axes([0.07, 0.07, 0.9, 0.9])
    xs, ys, cols, alphas, ring_x, ring_y = [], [], [], [], [], []
    order = []
    for i in range(ch["n"]):
        p = ch["profile"][i]
        probs = pr["class_probabilities"][p]
        g = max(range(4), key=lambda k: probs[k])
        sure = probs[g] >= 0.8
        order.append((sure, i, g))
        if pr["answers"][p] == target:
            ring_x.append(ch["x"][i])
            ring_y.append(ch["y"][i])
    order.sort()
    for sure, i, g in order:
        xs.append(ch["x"][i])
        ys.append(ch["y"][i])
        cols.append(GROUP_COLORS[g])
        alphas.append(0.8 if sure else 0.25)
    ax.scatter(xs, ys, s=2.2, c=cols, alpha=alphas, lw=0)
    if rings:
        ax.scatter(ring_x, ring_y, s=22, facecolor="none", edgecolor=INK, lw=1.15)
    lim = 3.6
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    ax.set_xticks([])
    ax.set_yticks([])
    for side in ("left", "bottom"):
        ax.spines[side].set_color(RULE)
    for g, cls in enumerate(model["classes"]):
        right, top = cls["center"][0] > 0, cls["center"][1] > 0
        ax.text(
            lim * (0.97 if right else -0.97),
            lim * (0.95 if top else -0.95),
            f"{CORNER[g]} {cls['weighted_share'] * 100:.0f}%",
            ha="right" if right else "left",
            va="top" if top else "bottom",
            fontsize=12,
            color=GROUP_COLORS[g],
            fontweight="bold",
            linespacing=1.15,
        )
    ax.set_xlabel("More developmental and language diagnoses", fontsize=13, color=INK2, loc="right", labelpad=3)
    ax.set_ylabel("More mental health diagnoses", fontsize=13, color=INK2, loc="top", labelpad=3)
    save(fig, out, "04_map" if rings else "04_map_plain")


# ---------------------------------------------------------------- slide 5: the replay, as an animated GIF


def replay(out: Path) -> None:
    """The site's replay of the 200 redraws for the ADHD-and-anxiety answers, as a looping GIF.

    One square per redraw of the families, filled in order and colored by the group those answers
    were put in, with the tallies counting up. Google Slides plays an animated GIF in place.
    """
    import io

    from PIL import Image

    f = load("extras.json")["followed"]
    seq = f["sequence"]
    names = {0: "fewer reported diagnoses", 1: "developmental and language", 2: "mental health and behavior", 3: "both"}
    order = sorted(set(seq), key=lambda g: -seq.count(g))
    cols = 20
    per_frame = 5
    frames, durations = [], []
    for shown in list(range(0, len(seq) + 1, per_frame)):
        fig = plt.figure(figsize=(4.6, 3.3))
        ax = fig.add_axes([0, 0, 1, 1])
        ax.set_xlim(0, 4.6)
        ax.set_ylim(3.3, 0)
        ax.axis("off")
        for j, g in enumerate(order):
            n = seq[:shown].count(g)
            ax.text(0.05, 0.28 + j * 0.42, f"{n}", fontsize=22, fontweight="bold", color=GROUP_COLORS[g], va="center")
            ax.text(0.68, 0.28 + j * 0.42, names[g], fontsize=LABEL, color=INK, va="center")
        ax.text(0.05, 0.28 + 2 * 0.42 - 0.08, f"of {len(seq)} redraws of the families", fontsize=TICK, color=INK2, va="center")
        size, gap, top = 0.19, 0.02, 1.18
        for i in range(len(seq)):
            r, c = divmod(i, cols)
            x, y = 0.05 + c * (size + gap), top + r * (size + gap)
            fill = GROUP_COLORS[seq[i]] if i < shown else BG
            ax.add_patch(plt.Rectangle((x, y), size, size, facecolor=fill, edgecolor=RULE if i >= shown else fill, lw=0.8))
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=150)
        plt.close(fig)
        buf.seek(0)
        frames.append(Image.open(buf).convert("RGB"))
        durations.append(60)
    durations[0] = 900
    durations[-1] = 8000
    pal = [im.quantize(colors=64, method=Image.Quantize.MEDIANCUT) for im in frames]
    pal[0].save(out / "05_replay.gif", save_all=True, append_images=pal[1:], duration=durations, loop=0, optimize=True, disposal=1)
    frames[-1].save(out / "05_replay_last.png")
    print("wrote", out / "05_replay.gif", len(frames), "frames")


# ---------------------------------------------------------------- slide 5: replication


def replication(out: Path) -> None:
    sims = load("simulations.json")["matched"]
    nums = load("numbers.json")
    real = sims["real"]["replication"]
    mark = sims["pass_mark"]
    rows = [
        ("held-out years", "New years: fit 2016–21, test 2022–24"),
        ("2025 forward test", "New survey: our model against 2025"),
        ("age 6-11 refit", "Ages 6–11 refit (same children)"),
        ("age 12-17 refit", "Ages 12–17 refit (same children)"),
    ]
    fig, ax = plt.subplots(figsize=(8.88, 3.6))
    fig.subplots_adjust(left=0.45, right=0.97, top=0.9, bottom=0.19)
    lo, hi = 0.4, 1.0
    ys = list(range(len(rows) + 1))[::-1]
    for y, (key, name) in zip(ys, rows, strict=False):
        v = real[key]
        ax.plot([lo, v], [y, y], color=RULE, lw=1.5, zorder=1)
        ax.scatter([v], [y], s=150, color=INK, zorder=3)
        ax.text(v + 0.025, y, f"{v:.2f}", va="center", fontsize=LABEL, fontweight="bold")
        ax.text(-0.02, y, name, transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=LABEL)
    km = nums["ari_kmeans"]["value"]
    y = ys[-1]
    ax.plot([lo, km], [y, y], color=RULE, lw=1.5, zorder=1)
    ax.scatter([km], [y], s=150, facecolor=BG, edgecolor=INK2, lw=1.6, zorder=3)
    ax.text(km + 0.025, y, f"{km:.2f}", va="center", fontsize=LABEL, color=INK2)
    ax.text(-0.02, y + 0.12, "k-means, swapped in later", transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=LABEL, color=INK2)
    ax.text(-0.02, y - 0.3, "0.49 to 0.66 on group surveys too", transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=TICK, color=INK2)
    ax.plot([-0.75, 1.0], [0.5, 0.5], transform=ax.get_yaxis_transform(), color=RULE, lw=1, clip_on=False)
    ax.axvline(mark, color=INK2, lw=1.2, ls=(0, (4, 3)), zorder=2)
    ax.text(mark, len(rows) + 0.55, f"Pass mark {mark:.2f}, set before fitting", ha="center", va="bottom", fontsize=TICK, color=INK2)
    ax.set_xlim(lo, hi)
    ax.set_ylim(-0.6, len(rows) + 0.5)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_xticks([0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0])
    ax.set_xlabel("Agreement between two sortings (adjusted Rand index)", fontsize=TICK, color=INK2)
    save(fig, out, "05_replication")


# ---------------------------------------------------------------- slide 6: design


def design(out: Path) -> None:
    """The simulation design, drawn in two builds: the models, then the surveys and the four checks."""
    for step in (1, 2):
        fig = plt.figure(figsize=(8.88, 3.7))
        ax = fig.add_axes([0, 0, 1, 1])
        ax.set_xlim(0, 8.88)
        ax.set_ylim(0, 3.7)
        ax.axis("off")

        def box(x, y, w, h, text, color, bold=False, size=LABEL, ax=ax):
            ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.08", facecolor=BG, edgecolor=color, lw=1.6))
            ax.text(x + 0.14, y + h / 2, text, ha="left", va="center", fontsize=size, color=INK, fontweight="bold" if bold else "normal", linespacing=1.25)

        def arrow(x0, y0, x1, y1, ax=ax):
            ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="-|>", color=INK2, lw=1.4, mutation_scale=14, shrinkA=0, shrinkB=0))

        box(0.02, 1.35, 1.75, 1.0, "8,891 real\nchildren", INK, bold=True)
        box(2.35, 2.1, 2.65, 1.5, "\nfour as fitted, pulled\ncloser, six or eight", NAVY, size=14)
        box(2.35, 0.02, 2.65, 1.85, "\nsmooth bell, three scales,\nblurred copy, two bells\n(one small subgroup)", GREEN, size=14)
        ax.text(2.49, 3.32, "With groups", color=NAVY, fontsize=LABEL, fontweight="bold", va="center")
        ax.text(2.49, 1.62, "No groups", color=GREEN, fontsize=LABEL, fontweight="bold", va="center")
        arrow(1.79, 2.0, 2.33, 2.75)
        arrow(1.79, 1.7, 2.33, 0.95)
        ax.text(1.86, 2.5, "fit", fontsize=TICK, color=INK2)
        if step == 2:
            box(5.45, 1.15, 1.45, 1.4, "50 to 100\nsimulated\nsurveys each", INK2, size=14)
            arrow(5.02, 2.75, 5.43, 2.15)
            arrow(5.02, 0.95, 5.43, 1.55)
            box(7.2, 0.55, 1.66, 2.6, "Four checks\n\n1  replication\n2  number of\n    groups\n3  bunching\n4  fit score", INK, size=14)
            arrow(6.92, 1.85, 7.18, 1.85)
        save(fig, out, f"06_design_{step}")


# ---------------------------------------------------------------- slide 8: separation


NG_NAMES = {
    "three_scales": "Three scales",
    "two_bells": "Two bells (small subgroup)",
    "smooth_bell": "Smooth bell",
    "blurred_copy": "Blurred copy",
    "gap_1_4": "Two bells, 40% further apart",
}


def separation(out: Path) -> None:
    sims = load("simulations.json")["matched"]
    kinds = {k["key"]: k for k in sims["kinds"]}
    sweep = sorted([k for k in sims["kinds"] if k["family"] == "groups" and k["separation"] is not None], key=lambda k: k["separation"])
    nogroups = [k for k in sims["kinds"] if k["family"] == "scales"]
    lo_ng = min(k["pass"] for k in nogroups)
    hi_ng = max(k["pass"] for k in nogroups)

    for step in (1, 2):
        fig, ax = plt.subplots(figsize=(8.88, 3.75))
        fig.subplots_adjust(left=0.1, right=0.6, top=0.93, bottom=0.26)
        xs = [k["separation"] for k in sweep]
        ys = [k["pass"] for k in sweep]
        if step == 2:
            ax.axhspan(lo_ng, hi_ng, color=GREEN, alpha=0.14, lw=0, zorder=0)
            ordered = sorted([k for k in nogroups if k["key"] != "gap_1_4"], key=lambda k: k["pass"])
            slots = [k["pass"] for k in ordered]
            for _ in range(50):  # spread the labels so that none overlap
                for j in range(1, len(slots)):
                    if slots[j] - slots[j - 1] < 11:
                        slots[j] = slots[j - 1] + 11
                shift = (sum(k["pass"] for k in ordered) - sum(slots)) / len(slots)
                slots = [v + shift for v in slots]
            for k, ly in zip(ordered, slots, strict=True):
                ax.plot([1.02, 1.035], [k["pass"], k["pass"]], color=GREEN, lw=2.2, clip_on=False, solid_capstyle="butt")
                ax.plot([1.037, 1.058], [k["pass"], ly], color=GREEN, lw=0.8, clip_on=False)
                ax.text(1.062, ly, f"{NG_NAMES[k['key']]} {k['pass']}", color=GREEN, fontsize=TICK, va="center", ha="left", clip_on=False)
            ax.text(1.062, slots[-1] + 11, "No groups", color=GREEN, fontsize=LABEL, fontweight="bold", va="center", ha="left", clip_on=False)
        ax.plot(xs, ys, color=NAVY, lw=2.2, zorder=2)
        ax.scatter(xs, ys, marker="s", s=55, color=NAVY, zorder=3)
        tuned = kinds["sep_0_9"]
        ax.annotate(
            f"Ten percent closer: {tuned['pass']}",
            xy=(0.9, tuned["pass"]),
            xytext=(0.66, 82),
            fontsize=TICK,
            color=NAVY,
            arrowprops=dict(arrowstyle="-", color=NAVY, lw=1, shrinkA=2, shrinkB=6),
        )
        low = kinds["sep_0_8"]
        ax.annotate(
            f"Twenty percent closer: {low['pass']}",
            xy=(0.8, low["pass"]),
            xytext=(0.585, 26),
            fontsize=TICK,
            color=NAVY,
            arrowprops=dict(arrowstyle="-", color=NAVY, lw=1, shrinkA=2, shrinkB=6),
        )
        top = kinds["four_groups"]
        ax.text(1.0, top["pass"] + 4, f"As fitted: {top['pass']}", ha="right", va="bottom", fontsize=TICK, color=NAVY)
        ax.set_xlim(0.58, 1.02)
        ax.set_ylim(0, 108)
        ax.set_yticks([0, 25, 50, 75, 100])
        ax.set_xticks([0.6, 0.7, 0.8, 0.9, 1.0])
        ax.set_xticklabels(["0.6", "0.7", "0.8", "0.9", "1.0\nas fitted"])
        ax.set_xlabel("How far apart the four groups are (share of fitted distance)", fontsize=TICK, color=INK2)
        ax.set_ylabel("Surveys passing all four, of 100", fontsize=TICK, color=INK2)
        ax.grid(axis="y", color=RULE, lw=0.8)
        ax.set_axisbelow(True)
        save(fig, out, f"08_separation_{step}")


# ---------------------------------------------------------------- slide 9: choosing K


def choose_k(out: Path) -> None:
    sims = load("simulations.json")["matched"]
    names = {
        "four_groups": "Four groups as fitted",
        "sep_0_9": "Four groups, ten percent closer",
        "two_bells": "Two bells (small subgroup)",
        "smooth_bell": "Smooth bell",
        "three_scales": "Three scales",
        "blurred_copy": "Blurred copy",
    }
    groups = {"four_groups", "sep_0_9"}
    rows = sims["select_k"]
    for step in (1, 2):
        fig, ax = plt.subplots(figsize=(8.88, 3.75))
        fig.subplots_adjust(left=0.41, right=0.95, top=0.97, bottom=0.17)
        for i, r in enumerate(rows):
            y = len(rows) - 1 - i + (0.35 if r["key"] in groups else 0)
            color = NAVY if r["key"] in groups else GREEN
            v = r["chose_four_and_pass"]
            show = step == 2 or r["key"] in groups
            if show:
                ax.barh(y, v, height=0.62, color=color, alpha=1 if r["key"] in groups else 0.85, lw=0)
                ax.text(v + 1.5, y, str(v), va="center", fontsize=LABEL, fontweight="bold", color=color)
            ax.text(-2, y - 0.05, names[r["key"]], ha="right", va="center", fontsize=LABEL, color=INK)
        ax.text(-2, len(rows) - 1 + 0.35 + 0.62, "Built with groups", ha="right", va="center", fontsize=TICK, color=NAVY, fontweight="bold")
        ax.text(-2, len(rows) - 3 + 0.62, "Built without groups", ha="right", va="center", fontsize=TICK, color=GREEN, fontweight="bold")
        ax.set_xlim(0, 105)
        ax.set_ylim(-0.5, len(rows) + 0.5)
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        ax.set_xticks([0, 25, 50, 75, 100])
        ax.set_xlabel("Of 100 surveys: chose four groups, then passed all four tests", fontsize=TICK, color=INK2)
        ax.grid(axis="x", color=RULE, lw=0.8)
        ax.set_axisbelow(True)
        save(fig, out, f"09_choose_k_{step}")


# ---------------------------------------------------------------- slides 10 and 11: strips


def strips(out: Path, name: str, rows, real: dict, panels, values, xlim, ticks, xlabel, real_label, real_steps=(True,), zero=False) -> None:
    """One mark per simulated survey, one row per generating model, a panel per measure."""
    for show_real in real_steps:
        fig, axes = plt.subplots(1, len(panels), figsize=(8.88, 3.75), sharey=True)
        axes = list(axes) if len(panels) > 1 else [axes]
        fig.subplots_adjust(left=0.34, right=0.955, top=0.86, bottom=0.17, wspace=0.2)
        for ax, (pkey, ptitle), (lo, hi), tks in zip(axes, panels, xlim, ticks, strict=True):
            for i, (key, _label, family, _bold, *rest) in enumerate(rows):
                faded = bool(rest and rest[0])
                y = len(rows) - 1 - i
                vs = values(key, pkey)
                if vs is None:
                    continue
                jit = [((j * 37) % 17 / 16 - 0.5) * 0.42 for j in range(len(vs))]
                if family == "groups":
                    ax.scatter(vs, [y + d for d in jit], marker="s", s=18, color=NAVY, alpha=0.3 if faded else 0.55, lw=0)
                else:
                    ax.scatter(
                        vs,
                        [y + d for d in jit],
                        marker="o",
                        s=22,
                        facecolor=GREEN if key in HUMP else "none",
                        edgecolor=GREEN,
                        alpha=0.35 if faded else (0.6 if key in HUMP else 0.85),
                        lw=1,
                    )
                ax.axhline(y, color=RULE, lw=0.6, zorder=0)
            if zero:
                ax.axvline(0, color=INK2, lw=0.9, ls=(0, (2, 2)), zorder=0)
            if show_real:
                rv = real[pkey]
                ax.axvline(rv, color=INK, lw=2.6, zorder=4)
                right = (rv - lo) / (hi - lo) > 0.5
                ax.text(
                    rv + (-1 if right else 1) * (hi - lo) * 0.015,
                    len(rows) - 0.45,
                    real_label(rv),
                    ha="right" if right else "left",
                    va="bottom",
                    fontsize=TICK,
                    fontweight="bold",
                    color=INK,
                )
            ax.set_title(ptitle, fontsize=TICK + 1, loc="left", pad=22, color=INK, fontweight="bold")
            ax.set_xlim(lo, hi)
            ax.set_xticks(tks)
            ax.set_xticklabels([signed(t) if zero else f"{t:,}" for t in tks])
            ax.spines["left"].set_visible(False)
            ax.tick_params(axis="y", length=0)
            ax.set_ylim(-0.6, len(rows) - 0.4)
        axes[0].set_yticks(range(len(rows)))
        axes[0].set_yticklabels([r[1] for r in rows][::-1], fontsize=TICK)
        for tick, r in zip(axes[0].get_yticklabels(), rows[::-1], strict=True):
            tick.set_color(NAVY if r[2] == "groups" else GREEN)
            if r[3]:
                tick.set_fontweight("bold")
            if len(r) > 4 and r[4]:
                tick.set_alpha(0.75)
        fig.text(0.34 + 0.64 / 2, 0.03, xlabel, ha="center", fontsize=TICK, color=INK2)
        save(fig, out, name if len(real_steps) == 1 else f"{name}_{1 if not show_real else 2}")


def bunching(out: Path) -> None:
    sims = load("simulations.json")["matched"]
    kinds = {k["key"]: k for k in sims["kinds"]}
    rows = [
        ("four_groups", "Four groups as fitted", "groups", False),
        ("sep_0_9", "Ten percent closer (tuned)", "groups", True),
        ("smooth_bell", "Smooth bell", "scales", False),
        ("two_bells", "Two bells (small subgroup)", "scales", False),
        ("gap_1_4", "Two bells pushed apart (tuned)", "scales", True),
    ]
    tuned = {"sep_0_9", "gap_1_4"}
    real = {"bunching2": sims["real"]["bunching2"]}

    def values(key, panel, show_tuned=True):
        b = kinds[key][panel]
        if not b or (key in tuned and not show_tuned):
            return None
        return b["values"]

    common = dict(
        panels=[("bunching2", "")],
        xlim=[(0, 230)],
        ticks=[[0, 50, 100, 150, 200]],
        xlabel="Bunching on two scales: how far the spread departs from one bell",
        real_label=lambda v: f"Real children {v:,.0f}",
    )
    strips(out, "10_bunching_1", rows, real, values=lambda k, p: values(k, p, False), real_steps=(False,), **common)
    strips(out, "10_bunching_2", rows, real, values=values, real_steps=(True,), **common)


def fit(out: Path) -> None:
    f = load("simulations.json")["matched"]["fit"]
    rows = [
        ("groups", "Four groups as fitted", "groups", False),
        ("tuned", "Ten percent closer", "groups", False),
        ("eight", "Eight groups", "groups", False),
        ("twobells", "Two bells (small subgroup)", "scales", False),
        ("bell", "Smooth bell", "scales", False),
    ]
    strips(
        out,
        "11_fit",
        rows,
        f["real"],
        [("four", "Four groups vs four scales"), ("eight", "Eight groups vs four scales")],
        lambda key, panel: f["generators"][key][panel]["values"],
        [(-1000, 2100), (-1000, 2100)],
        [[-1000, 0, 1000, 2000], [0, 1000, 2000]],
        "BIC gap per simulated survey:   \u2190 favors groups   |   favors scales \u2192",
        lambda v: f"Real children {signed(v)}",
        real_steps=(False, True),
        zero=True,
    )


# ---------------------------------------------------------------- slide 12: missed care


def care(out: Path) -> None:
    o = load("extras.json")["outcomes"]["forgone_care"]
    pred = [r for r in load("simulations.json")["prediction"] if r["outcome"] == "forgone_care"]
    label = next(r for r in pred if r["model"] == "class")
    group_names = ["Fewer\nreported", "Develop.\nand language", "Mental health\nand behavior", "Both"]
    for step in (1, 2):
        fig, axes = plt.subplots(1, 2, figsize=(8.88, 3.6), sharey=True, gridspec_kw={"width_ratios": [1.3, 1]})
        fig.subplots_adjust(left=0.1, right=0.98, top=0.84, bottom=0.2, wspace=0.1)
        panels = [
            (axes[0], "By group", group_names, o["by_group"], GROUP_COLORS),
            (axes[1], "By number of diagnoses", [r["label"] for r in o["by_count"]], o["by_count"], None),
        ]
        for n, (ax, title, names, rows, colors) in enumerate(panels):
            ax.grid(axis="y", color=RULE, lw=0.8)
            ax.set_axisbelow(True)
            ax.tick_params(axis="x", length=0)
            if step == 1 and n == 1:
                ax.set_xticks([])
                ax.spines["bottom"].set_color(BG)
                continue
            xs = range(len(rows))
            shares = [r["share"] * 100 for r in rows]
            if colors is None:
                ax.bar(xs, shares, color=BG, edgecolor=INK2, lw=1.8, width=0.66)
            else:
                ax.bar(xs, shares, color=colors, width=0.66)
            for x, r, sh in zip(xs, rows, shares, strict=True):
                ax.plot([x, x], [r["low"] * 100, r["high"] * 100], color=INK, lw=1.2)
                ax.text(x, r["high"] * 100 + 1, f"{sh:.1f}%", ha="center", va="bottom", fontsize=TICK, color=INK)
            ax.set_xticks(list(xs))
            ax.set_xticklabels(names, fontsize=12)
            ax.set_title(title, fontsize=LABEL, loc="left", fontweight="bold", pad=12)
        axes[0].set_ylim(0, 33)
        axes[0].set_yticks([0, 10, 20, 30])
        axes[0].set_yticklabels(["0", "10%", "20%", "30%"])
        axes[0].set_ylabel("Missed care, past year", fontsize=TICK, color=INK2)
        save(fig, out, f"12_care_{step}")
    print(f"label in place of count: {label['improvement']:.1f}% ({label['refit_low']:.1f} to {label['refit_high']:.1f})")


# ---------------------------------------------------------------- closing: the four verdicts


def verdict(out: Path) -> None:
    """The four checks and what each one said, in the order of the talk."""
    m = load("simulations.json")["matched"]
    ng = [k["pass"] for k in m["kinds"] if k["family"] == "scales"]
    ck = max(r["chose_four_and_pass"] for r in m["select_k"] if r["key"] not in ("four_groups", "sep_0_9"))
    rows = [
        ("1  Replication", f"surveys with no groups pass {min(ng)} to {max(ng)} times in 100", "weak", INK2),
        ("2  Number of groups", f"no-group surveys still end like ours up to {ck} in 100", "weak", INK2),
        ("3  Bunching", "tuned models with and without groups both match", "can't decide", INK2),
        ("4  Fit score", "real children past every survey built with groups", "favors scales", GREEN),
    ]
    fig = plt.figure(figsize=(8.88, 2.3))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 8.88)
    ax.set_ylim(2.3, 0)
    ax.axis("off")
    for i, (name, what, said, color) in enumerate(rows):
        y = 0.3 + i * 0.55
        ax.text(0.05, y, name, fontsize=17, fontweight="bold", va="center", color=INK)
        ax.text(2.55, y, what, fontsize=15, va="center", color=INK2)
        ax.text(8.83, y, said, fontsize=17, fontweight="bold", va="center", ha="right", color=color)
        if i < 3:
            ax.plot([0.05, 8.83], [y + 0.275, y + 0.275], color=RULE, lw=0.9)
    save(fig, out, "14_verdict")


# ---------------------------------------------------------------- backup: the fit table


def fit_table(out: Path) -> None:
    """The paper's model-comparison table (written by make_paper_tables.py), redrawn for a backup slide."""
    tex = (ROOT / "paper" / "generated" / "table_fit.tex").read_text()
    keep = ["Four scales, spread of two bells", "Four scales, one bell", "Three scales", "Two scales, two groups on top", "Eight groups", "Four groups (ours)"]
    rows = []
    for line in tex.splitlines():
        cells = [c.strip().replace("$-$", "−").replace("\\", "").strip() for c in line.split("&")]
        if len(cells) == 5 and cells[0] in keep:
            rows.append([cells[0], cells[1], cells[3], cells[4]])
    fig = plt.figure(figsize=(8.88, 2.9))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 8.88)
    ax.set_ylim(len(rows) + 1, 0)
    ax.axis("off")
    cols = [(0.1, "left"), (5.6, "right"), (7.0, "right"), (8.75, "right")]
    for (x, ha), head in zip(cols, ["Model", "Parameters", "BIC", "Difference"], strict=True):
        ax.text(x, 0.5, head, ha=ha, va="center", fontsize=LABEL, fontweight="bold")
    ax.plot([0.1, 8.75], [0.95, 0.95], color=INK2, lw=1)
    for i, row in enumerate(rows):
        for (x, ha), val in zip(cols, row, strict=True):
            ax.text(x, i + 1.45, val, ha=ha, va="center", fontsize=LABEL, color=INK)
    save(fig, out, "15_fit_table")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--fonts", type=Path, default=None, help="folder of IBM Plex Sans .ttf files")
    ap.add_argument("--out", type=Path, default=ROOT / "docs" / "talk")
    args = ap.parse_args()
    setup_fonts(args.fonts)
    args.out.mkdir(parents=True, exist_ok=True)
    for make in (fit_table, litman, answers, flags, child_map, replay, replication, design, separation, choose_k, bunching, fit, care, verdict):
        make(args.out)
    child_map(args.out, rings=False)


if __name__ == "__main__":
    main()
