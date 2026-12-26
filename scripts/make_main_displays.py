"""The figures and Tables 2 to 4 of the paper, all but the study design, which is drawn in paper/figures/design.tex.

Reads reports/tables and writes paper/generated/ and reports/figures/results/.
The figures are PDFs, so that they stay sharp in print, drawn at the size at
which they are printed (6.5 inches wide). One color belongs to one thing in
every figure: blue for surveys with subtypes, green for surveys without, and
orange for the real survey. Shape or position always says the same as color.

Usage::

    python scripts/make_main_displays.py
"""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from _common import MAIN_YEARS, REPO, load_analysis, log  # noqa: E402
from make_paper_tables import OUT, TABLES, simple_table  # noqa: E402
from make_planned_tables import DEVELOPMENTAL, FIGURES, MENTAL, PASS, TESTS, best_fits, load, wilson  # noqa: E402
from nsch_subtypes.validate import adjusted_rand_index  # noqa: E402

WITH, WITHOUT, REAL, QUIET, BOTH = "#0b5394", "#1b9e77", "#b84a00", "#5f5f5f", "#7b4a9e"
INK = {WITH: WITH, WITHOUT: "#147a5b", BOTH: BOTH}  # the shade for text, dark enough to read
ROWS = {
    "four_groups": "Four simple subtypes",
    "eight_groups": "Eight simple subtypes",
    "linked_groups": "Four subtypes, linked diagnoses",
    "three_scales": "Three dimensions",
    "four_scales": "Four dimensions",
    "three_scales_linked": "Three dimensions, extra pairs",
    "free_scales": "Three dimensions, uneven spread",
    "hybrid": "Subtypes and four dimensions",
}
SUBTYPES = ("four_groups", "eight_groups", "linked_groups")
GROUPS = {  # the names of the tables, and those of the paper
    "Fewer reported diagnoses": "Fewer reported\ndiagnoses",
    "Developmental and language": "Developmental\nand language",
    "Mental health and behavior": "Mental health\nand behavior",
    "Both kinds": "Developmental\nand mental health",
}
LABELS = {
    "speech": "Speech or language disorder",
    "behavior": "Behavior or conduct problems",
    "headache": "Headaches or migraine",
    "blood": "Blood disorder",
    "deafness": "Hearing problems",
    "blindness": "Vision problems",
    "adhd": "ADHD",
}
STYLE = {
    "font.family": "sans-serif",
    "font.sans-serif": ["Liberation Sans", "Arial", "Helvetica", "DejaVu Sans"],
    "font.size": 9,
    "axes.titlesize": 9,
    "axes.labelsize": 9,
    "xtick.labelsize": 8,
    "ytick.labelsize": 9,
    "ytick.major.size": 0,
    "axes.linewidth": 0.7,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "pdf.fonttype": 42,
}


def save(fig, name: str) -> None:
    fig.savefig(FIGURES / f"{name}.pdf", metadata={"CreationDate": None})
    plt.close(fig)


def color(key: str) -> str:
    return BOTH if key == "hybrid" else WITH if key in SUBTYPES else WITHOUT


def marker(key: str) -> str:
    return "D" if key == "hybrid" else "s" if key in SUBTYPES else "o"


def places(keys) -> dict[str, float]:
    """Rows from the top, with a gap and a heading above each kind of model."""
    return {key: i + (1 if key in SUBTYPES else 3.2 if key == "hybrid" else 2.1) for i, key in enumerate(keys)}


def name_rows(ax, at: dict[str, float]) -> None:
    ax.set_yticks(list(at.values()), [ROWS[k] for k in at])
    ax.tick_params(axis="y", length=0)
    first = next(k for k in at if k not in SUBTYPES)
    for key, text in ((next(iter(at)), "With subtypes"), (first, "Without subtypes"), ("hybrid", "Both combined")):
        ax.annotate(
            text,
            (0, at[key] - 0.85),
            xycoords=("axes fraction", "data"),
            xytext=(-5, 0),
            textcoords="offset points",
            ha="right",
            va="center",
            fontweight="bold",
            color=INK[color(key)],
        )


# ---------------------------------------------------------------- figures


def figure_idea() -> None:
    """Made-up data on one trait: sorted into three groups, children replicate whether or not they come in three kinds."""
    rng = np.random.default_rng(0)
    n = 4000

    def kinds() -> np.ndarray:
        return rng.normal(np.array([-1.55, 0, 1.55])[rng.choice(3, n, p=[0.3, 0.4, 0.3])], 0.36)

    def degree() -> np.ndarray:
        return rng.normal(0, 1.25, n)

    def cuts(x: np.ndarray) -> np.ndarray:  # k-means on one trait: three groups, each around its own mean
        centers = np.quantile(x, [0.15, 0.5, 0.85])
        for _ in range(500):
            nearest = np.abs(x[:, None] - centers).argmin(axis=1)
            centers = np.array([x[nearest == g].mean() for g in range(3)])
        return (centers[1:] + centers[:-1]) / 2

    fig, axes = plt.subplots(2, 2, figsize=(6.5, 3.8), sharex=True, sharey=True, layout="constrained")
    fig.get_layout_engine().set(hspace=0.06, wspace=0.08)
    bins, tints = np.linspace(-3.9, 3.9, 66), {WITH: ("#9fc1e0", "#4a86bd", "#0b3d6e"), WITHOUT: ("#a6dcc9", "#4db592", "#0d6148")}
    rows = (("Three subtypes", kinds, WITH), ("No subtypes: children differ only by degree", degree, WITHOUT))
    for pair, (title, make, ink) in zip(axes, rows, strict=True):
        samples = [make(), make()]
        found = [cuts(x) for x in samples]
        score = adjusted_rand_index(np.searchsorted(found[0], samples[1]), np.searchsorted(found[1], samples[1]))
        log(f"   idea, {title}: agreement {score:.2f}")
        for ax, x, cut, which in zip(pair, samples, found, ("first sample", "new sample"), strict=True):
            for g, tint in enumerate(tints[ink]):  # bins end at the cuts, so no bar holds two groups
                low, high = [(bins[0], cut[0]), (cut[0], cut[1]), (cut[1], bins[-1])][g]
                edges = np.linspace(low, high, round((high - low) / 0.14) + 1)
                ax.hist(x, bins=edges, weights=np.full(n, 0.14 / (edges[1] - edges[0])), color=tint)
            top = 250
            for c in cut:
                ax.axvline(c, color="black", linewidth=0.9, linestyle=(0, (4, 2)))
            edges = [-3.0, *cut, 3.0]
            for g in range(3):
                ax.text((edges[g] + edges[g + 1]) / 2, 1.05 * top, f"Group {g + 1}", ha="center", va="bottom", fontsize=8)
            ax.set(yticks=[], xticks=[], xlim=(-3.9, 3.9), ylim=(0, 1.04 * top))
            ax.set_title(f"{title.split(':')[0]}, {which}", loc="left", fontweight="bold", color=INK[ink], pad=16)
        pair[1].text(0.99, 0.80, f"Agreement\nscore {score:.2f}", transform=pair[1].transAxes, ha="right", va="top", fontsize=8)
    for ax in axes.flat:
        ax.set_xlabel("A trait, from low to high", fontsize=8)
    for ax in axes[:, 0]:
        ax.set_ylabel("Number of people", fontsize=8)
    save(fig, "idea")


def figure_profiles() -> None:
    """Diagnosis rates in the four groups: diagnoses down, groups across, the diagnoses that name the groups set apart."""
    model = json.loads((REPO / "site" / "static" / "data" / "model.json").read_text())
    flags = [c["flag"] for c in model["conditions"]]
    labels = {c["flag"]: c["label"] for c in model["conditions"]} | LABELS
    children = pd.read_csv(TABLES / "children_by_group.csv").groupby("group").children.first()
    names = ("Fewer\nreported\ndiagnoses", "Developmental\nand\nlanguage", "Mental\nhealth and\nbehavior", "Developmental\nand mental\nhealth")
    heads = [f"All\nchildren\nn = {children['All children']:,d}"]
    for shown, name in zip(names, GROUPS, strict=True):
        heads.append(f"{shown}\nn = {children[name]:,d}")
    table, _ = load_analysis(MAIN_YEARS)
    columns = [[float(table[f].mean()) for f in flags], *(c["rates"] for c in model["classes"])]
    across = (0, 1.15, 2.15, 3.15, 4.15)
    rest = [f for f in flags if f not in DEVELOPMENTAL + MENTAL]
    rest.sort(key=lambda f: -sum(c["rates"][flags.index(f)] for c in model["classes"]))
    blocks = (("Developmental and language diagnoses", DEVELOPMENTAL), ("Mental health and behavior diagnoses", MENTAL), ("Other diagnoses", rest))
    fig, ax = plt.subplots(figsize=(6.5, 5.9), layout="constrained")
    shade, ticks, y = plt.get_cmap("Greys"), [], 0.0
    for label, block in blocks:
        ax.text(-0.56, y, label, ha="right", va="center", fontweight="bold")
        for flag in block:
            y += 1
            ticks.append((y, labels[flag]))
            for x, rates in zip(across, columns, strict=True):
                rate = rates[flags.index(flag)]
                ax.add_patch(plt.Rectangle((x - 0.5, y - 0.5), 1, 1, facecolor=shade(0.85 * rate), edgecolor="white", linewidth=0.8))
                ax.text(x, y, "<1" if rate < 0.005 else f"{100 * rate:.0f}", ha="center", va="center_baseline", color="white" if rate > 0.72 else "black")
        y += 1.3
    ax.set(xlim=(-0.5, 4.65), ylim=(y - 0.75, -0.65))
    ax.set_yticks([v for v, _ in ticks], [name for _, name in ticks], va="center_baseline")
    ax.set_xticks(across, heads, fontsize=8)
    ax.xaxis.tick_top()
    ax.xaxis.set_label_position("top")
    ax.tick_params(length=0)
    ax.spines[:].set_visible(False)
    save(fig, "profiles")


def pass_counts(d: dict) -> dict[str, dict[str, tuple[int, int]]]:
    return {
        "always": {k: (int(d["four"][("partly", k)]), 100) for k in ROWS},
        "rule": {k: (int(d["rule"][k]), int(d["rule_n"][k])) for k in ROWS},
        "any": {k: (int(d["any"][k]), int(d["any_n"][k])) for k in ROWS if k in d["any"].index},
        "planned": {k: tuple(int(v) for v in d["bic_pass"].loc[("partly", k), ["sum", "size"]]) for k in ROWS},
    }


def figure_passes(d: dict) -> None:
    """The main result: how often simulated surveys pass each analysis, by the model they come from."""
    counts, at = pass_counts(d), places(ROWS)
    panels = (
        ("planned", "(a) Planned\nanalysis", "failed"),
        ("always", "(b) Always four\ngroups", "passed"),
        ("rule", "(c) Second rule,\nthen tests", "passed"),
        ("any", "(d) Second rule,\nany number", "passed"),
    )
    fig, axes = plt.subplots(1, 4, figsize=(7.2, 3.8), sharey=True, layout="constrained")
    fig.get_layout_engine().set(wspace=0.04)
    for ax, (which, title, real) in zip(axes, panels, strict=True):
        for key, y in at.items():
            if key not in counts[which]:
                continue
            x, n = counts[which][key]
            low, high = wilson(x, n)
            ax.plot([low, high], [y, y], color=color(key), linewidth=1.5, solid_capstyle="butt")
            ax.plot(100 * x / n, y, marker(key), color=color(key), markersize=4.6)
            right = high < 82
            ax.annotate(
                f"{100 * x / n:.0f}",
                (high if right else low, y),
                xytext=(4 if right else -4, 0),
                textcoords="offset points",
                va="center",
                ha="left" if right else "right",
                fontsize=8,
            )
        ax.set(xlim=(-6, 106), xticks=[0, 50, 100], ylim=(max(at.values()) + 0.6, -0.35))
        ax.set_title(title, loc="left", fontweight="bold", pad=17)
        ax.set_xlabel(f"% of {counts[which]['three_scales'][1]} simulated\nsurveys that passed", fontsize=8.5)
        ax.text(0, 1.03, f"Real survey: {real}", transform=ax.transAxes, color=REAL, va="bottom", fontsize=8.5)
        ax.grid(axis="x", color="#e2e2e2", linewidth=0.6)
        ax.set_axisbelow(True)
    name_rows(axes[0], at)
    save(fig, "passes")


def figure_same_groups() -> dict[str, float]:
    """Diagnosis rates in the four groups of simulated surveys, as the difference from the real children's four groups."""
    frame = pd.read_csv(TABLES / "group_profiles.csv")
    named = DEVELOPMENTAL + MENTAL
    model = json.loads((REPO / "site" / "static" / "data" / "model.json").read_text())
    labels = {c["flag"]: c["label"] for c in model["conditions"]} | LABELS
    flags = [c["flag"] for c in model["conditions"]]
    real = frame[frame.data == "real"].set_index("group")[flags]
    y_of = {flag: i + (0.6 if flag in MENTAL else 0) for i, flag in enumerate(named)}
    shown = {"three_scales": (-0.30, "white"), "four_scales": (-0.10, WITHOUT), "four_groups": (0.10, WITH), "linked_groups": (0.30, "white")}
    outside = pd.DataFrame(0, index=named, columns=list(shown))
    fig, axes = plt.subplots(1, 4, figsize=(6.5, 5.0), sharey=True, layout="constrained")
    fig.get_layout_engine().set(wspace=0.04)
    for g, (ax, title) in enumerate(zip(axes, GROUPS.values(), strict=True)):
        ax.axvline(0, color=REAL, linewidth=1.4, zorder=1.5)
        for name, (shift, face) in shown.items():
            part = 100 * (frame[(frame.data == name) & (frame.group == g)][named] - real.loc[g, named])
            for flag, y in y_of.items():
                low, middle, high = np.percentile(part[flag], [5, 50, 95])
                missed = low > 0 or high < 0
                outside.loc[flag, name] += int(missed)
                ax.plot([low, high], [y + shift] * 2, color=color(name), linewidth=2.2 if missed else 1.0, solid_capstyle="butt", zorder=2)
                ax.plot(middle, y + shift, marker(name), markerfacecolor=face, markeredgecolor=color(name), markersize=3.2, markeredgewidth=0.9, zorder=3)
        ax.set(ylim=(max(y_of.values()) + 0.6, -0.6))
        ax.set_title(title, loc="left", fontweight="bold", fontsize=8.5)
        ax.grid(axis="x", color="#e2e2e2", linewidth=0.6)
        ax.set_axisbelow(True)
    reach = max(max(abs(v) for v in ax.get_xlim()) for ax in axes)
    for ax in axes:
        ax.set(xlim=(-reach, reach), xticks=[t for t in (-40, -20, 0, 20, 40) if abs(t) <= reach])
    axes[0].set_yticks(list(y_of.values()), [labels[f] for f in named])
    axes[0].tick_params(axis="y", length=0)
    fig.legend(
        handles=[
            plt.Line2D([], [], color=color(k), marker=marker(k), markerfacecolor=face, markersize=4, linewidth=1.3, label=ROWS[k])
            for k, (_, face) in shown.items()
        ],
        loc="outside upper center",
        ncols=2,
        frameon=False,
        fontsize=8.5,
    )
    fig.supxlabel("Children in the group with the diagnosis: simulated minus real (percentage points)", fontsize=9)
    save(fig, "same_groups")
    plain = ("three_scales", "four_scales")
    away = {name: (frame[frame.data == name].groupby("group")[flags].median() - real).abs() for name in shown}
    return {
        "outside": int(outside[list(plain)].to_numpy().sum()),
        "adhd_outside": int(outside.loc["adhd", list(plain)].sum()),
        **{f"outside_{name}": int(outside[name].sum()) for name in shown},
        **{f"beyond_{name}": int((away[name][named] > 0.10).to_numpy().sum()) for name in shown},
        "named": max(away[name][named].drop(columns="speech").to_numpy().max() for name in plain),
        "speech": away["four_scales"].loc[3, "speech"],
        "speech_real": real.loc[3, "speech"],
        "speech_made": frame[(frame.data == "four_scales") & (frame.group == 3)].speech.median(),
        "within": sum(int((away[name][named] <= 0.10).to_numpy().sum()) for name in plain),
        "rest": max(away[name].drop(columns=named).to_numpy().max() for name in plain),
    }


def figure_scores(d: dict) -> None:
    """Scores of simulated surveys on the four tests at four groups, the real survey's, and how unusual the four are together."""
    at = places(ROWS)
    fig, axes = plt.subplots(1, 5, figsize=(6.5, 4.0), sharey=True, layout="constrained", width_ratios=(1, 1, 1, 1, 0.9))
    fig.get_layout_engine().set(wspace=0.03)
    rng = np.random.default_rng(0)
    titles = ("Across years", "New children", "Ages 6 to 11", "Ages 12 to 17")
    for ax, test, title, real in zip(axes, TESTS, titles, d["real_four"], strict=False):
        for key, y in at.items():
            x = d["scores"].loc[("partly", key), test].to_numpy()
            ax.plot(x, y + rng.uniform(-0.27, 0.27, len(x)), marker(key), color=color(key), alpha=0.4, markersize=2.3, markeredgewidth=0)
            ax.plot([x.mean()] * 2, [y - 0.36, y + 0.36], color="black", linewidth=1.8)
        ax.axvline(PASS, color=QUIET, linewidth=0.9, linestyle=(0, (4, 3)), zorder=1)
        ax.axvline(real, color=REAL, linewidth=1.5, zorder=1.5)
        ax.set(xlim=(0.35, 1.02), xticks=[0.5, 0.7, 0.9], ylim=(max(at.values()) + 0.6, -0.35))
        ax.set_title(title, loc="left", fontweight="bold", pad=17, fontsize=8.5)
        ax.text(0, 1.03, f"Real: {real:.2f}", transform=ax.transAxes, color=REAL, va="bottom", fontsize=8)
        ax.set_xlabel("Agreement score", fontsize=8)
    axes[0].text(PASS - 0.015, 0.15, "0.65", ha="right", va="center", fontsize=7.5, color=QUIET)
    for key, y in at.items():
        far = int(d["far_four"].loc[("partly", key)].far)
        axes[4].text(
            0.08,
            y,
            f"{far}" if far >= 5 else f"{far}: ruled out",
            va="center",
            fontsize=8.5,
            fontweight="bold" if far < 5 else "normal",
            transform=axes[4].get_yaxis_transform(),
        )
    axes[4].set_title("Surveys as far\nout as the real\none, of 100$^{*}$", loc="left", fontsize=8, pad=3)
    axes[4].set_xticks([])
    axes[4].spines[["left", "bottom"]].set_visible(False)
    axes[4].tick_params(length=0)
    name_rows(axes[0], at)
    save(fig, "scores")


# ---------------------------------------------------------------- tables


def table_children() -> str:
    """Characteristics of the children, all and by group; percentages and means are weighted."""
    basic = pd.read_csv(TABLES / "children_by_group.csv")
    more = pd.read_csv(TABLES / "sample_by_group.csv")
    size = basic.groupby("group").children.first()
    names = ["All children", *GROUPS]
    model = json.loads((REPO / "site" / "static" / "data" / "model.json").read_text())
    of_us = [1.0, *(c["weighted_share"] for c in model["classes"])]
    value = basic.set_index(["trait", "group"]).share

    def row(label: str, cells) -> str:
        return f"{label} & " + " & ".join(cells) + " \\\\"

    def percent(trait: str) -> list[str]:
        return [f"{100 * value[trait, g]:.0f}" for g in names]

    body = [
        row("Children in the sample, number", [f"{size[g]:,d}" for g in names]),
        row("Share of US autistic children, \\%", [f"{100 * v:.0f}" for v in of_us]),
        row("Diagnoses out of 18, mean", [f"{value['Mean number of the 18 diagnoses', g]:.1f}" for g in names]),
        row("Age in years, mean", [f"{value['Mean age', g]:.1f}" for g in names]),
        row("Boys, \\%", percent("Boys")),
        "\\addlinespace",
        "Autism as rated by the parent, \\% & & & & & \\\\",
        *(row(f"\\quad {level.capitalize()}", percent(f"Autism rated {level}")) for level in ("mild", "moderate", "severe")),
    ]
    kept = {
        "Race and ethnicity": {
            "Asian, non-Hispanic": "Asian",
            "Black, non-Hispanic": "Black",
            "Hispanic": "Hispanic",
            "White, non-Hispanic": "White",
            "Other or more than one race, non-Hispanic": "Other or more than one race",
        },
        "Household income": {
            "Below 100% of the poverty line": "Below the federal poverty line",
            "100% to 199%": "100\\% to 199\\% of the line",
            "200% to 399%": "200\\% to 399\\%",
            "400% or more": "400\\% or more",
        },
    }
    share = more.set_index(["characteristic", "level", "group"]).share
    for characteristic, levels in kept.items():
        body += ["\\addlinespace", f"{characteristic}, \\% & & & & & \\\\"]
        body += [row(f"\\quad {shown}", [f"{100 * share[characteristic, level, g]:.0f}" for g in names]) for level, shown in levels.items()]
    head = [
        " & All & Fewer reported & Developmental & Mental health & Developmental \\\\",
        " & children & diagnoses & and language & and behavior & and mental health \\\\",
    ]
    return simple_table("lccccc", head, body)


def table_tests() -> str:
    """The four tests: the two models, the children sorted, and the real survey's scores under three ways of forming groups."""
    checks = pd.read_csv(TABLES / "checks_by_k.csv").set_index("K")[["held-out years", "2025 forward test", "age 6-11 refit", "age 12-17 refit"]]
    merged = pd.read_csv(TABLES / "merged_tests.csv").query("data == 'real'")[TESTS].iloc[0]
    refits = pd.read_csv(TABLES / "replication_refits.csv")
    columns = [checks.loc[8].to_numpy(), checks.loc[4].to_numpy(), merged.to_numpy(float)]
    what = (
        ("Across years", "2016 to 2021", "2022 to 2024", "4,316 surveyed in 2022 to 2024"),
        ("New children", "2016 to 2024", "2025", "1,505 surveyed in 2025"),
        ("Ages 6 to 11$^{a}$", "All ages", "Ages 6 to 11", "3,917 aged 6 to 11"),
        ("Ages 12 to 17$^{a}$", "All ages", "Ages 12 to 17", "4,974 aged 12 to 17"),
    )

    def cell(score: float) -> str:
        return f"{score:.2f}" if score >= PASS else f"\\textit{{{score:.2f}}}$^{{*}}$"

    body = [" & ".join([*names, *(cell(c[i]) for c in columns)]) + " \\\\" for i, names in enumerate(what)]
    passed = ["yes" if (c >= PASS).all() else "no" for c in columns]
    share = f"{100 * (refits[TESTS] >= PASS).all(axis=1).mean():.0f}\\%"
    body += [
        "\\addlinespace",
        "\\multicolumn{4}{l}{Replicated in all four tests?} & " + " & ".join(passed) + " \\\\",
        "\\multicolumn{4}{l}{Random samples of the same children that passed all four tests$^{c}$} & -- & " + share + " & -- \\\\",
    ]
    head = [
        " & & & & \\multicolumn{3}{c}{Agreement score of the real survey} \\\\",
        "\\cmidrule(lr){5-7}",
        " & \\multicolumn{2}{c}{Children each model was built from} & & Eight groups & Four groups & Four groups, some \\\\",
        "\\cmidrule(lr){2-3}",
        "Test & First model & Second model & Children sorted by both & (planned) & (second rule) & diagnoses merged$^{b}$ \\\\",
    ]
    return simple_table("llllccc", head, body)


def table_models(d: dict) -> str:
    """How the real survey compares with each model: resamples, scores, BIC and prediction, the last two against four dimensions."""
    bic, held = best_fits().bic.round(), pd.read_csv(TABLES / "heldout_exact.csv").set_index(["scored on", "model"])
    fit = {
        "four_groups": "classes_4",
        "eight_groups": "classes_8",
        "linked_groups": "linked_Four",
        "three_scales": "scales_3",
        "four_scales": "scales_4",
        "three_scales_linked": "linked_3",
        "hybrid": "hybrid_4_2",
    }

    def verdict(kind: str, key: str) -> str:  # worse or better only beyond two standard errors
        r = held.loc[(kind, key)]
        away = -r.minus_four_scales
        return "similar" if abs(away) < 2 * r.se_four_scales else "worse" if away > 0 else "better"

    kinds = list(dict.fromkeys(held.index.get_level_values(0)))
    refits = pd.read_csv(TABLES / "replication_refits.csv")
    body = ["\\emph{With subtypes} & & & & & & \\\\"]
    for key, name in ROWS.items():
        if key in ("three_scales", "hybrid"):
            body += ["\\addlinespace", f"\\emph{{{'Without subtypes' if key == 'three_scales' else 'Both combined'}}} & & & & & & \\\\"]
        far = int(d["far_four"].loc[("partly", key)].far)
        cells = [f"\\quad {name}", f"{d['joint'][key]:.0f}\\%", "yes" if far < 5 else "no"]
        cells.append(f"{bic[fit[key]] - min(bic[m] for m in fit.values()):,.0f}" if key in fit else "--")
        cells += ["reference"] * 3 if key == "four_scales" else [verdict(k, key) if (k, key) in held.index else "--" for k in kinds]
        body.append(" & ".join(cells) + " \\\\")
    body += ["\\addlinespace", f"Real survey & {100 * (refits[TESTS] >= PASS).all(axis=1).mean():.0f}\\% & & & & & \\\\"]
    head = [
        " & \\multicolumn{2}{c}{Does it give scores} & \\multicolumn{4}{c}{How well does it describe the diagnoses?$^{c}$} \\\\",
        " & \\multicolumn{2}{c}{like the real ones?} & \\multicolumn{4}{c}{} \\\\",
        "\\cmidrule(lr){2-3}\\cmidrule(lr){4-7}",
        " & Random samples & Ruled out & BIC above & \\multicolumn{3}{c}{Prediction of other children,$^{d}$ against four dimensions} \\\\",
        "\\cmidrule(lr){5-7}",
        "Model & that passed$^{a}$ & by scores?$^{b}$ & the best & Random fifths & 2022 to 2024 & 2025 \\\\",
    ]
    return simple_table("lcccccc", head, body)


def main() -> None:
    plt.rcParams.update(STYLE)
    d = load()
    figure_idea()
    figure_profiles()
    figure_passes(d)
    away = figure_same_groups()
    figure_scores(d)
    log("   " + ", ".join(f"{k} {v:.3f}" for k, v in away.items()))
    macros = {
        "SameWithin": f"{away['within']}",
        "SameNamed": f"{100 * away['named']:.0f}",
        "SameRest": f"{100 * away['rest']:.0f}",
        "SpeechReal": f"{100 * away['speech_real']:.0f}",
        "SameOutside": f"{away['outside']}",
        "AdhdOutside": f"{away['adhd_outside']}",
        "SpeechMade": f"{100 * away['speech_made']:.0f}",
        "SameOutsideThree": f"{away['outside_three_scales']}",
        "SameOutsideFour": f"{away['outside_four_scales']}",
        "SameOutsideSimple": f"{away['outside_four_groups']}",
        "SameOutsideLinked": f"{away['outside_linked_groups']}",
        "SameBeyondSimple": f"{away['beyond_four_groups']}",
        "SameBeyondLinked": f"{away['beyond_linked_groups']}",
    }
    files = {
        "table_children": table_children(),
        "table_tests": table_tests(),
        "table_models": table_models(d),
        "display_numbers": "\n".join(
            ["% Generated by scripts/make_main_displays.py. Do not edit by hand.", *(f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in macros.items())]
        ),
    }
    for name, text in files.items():
        (OUT / f"{name}.tex").write_text(text + "\n")
    log(f"wrote 5 figures to {FIGURES} and {len(files)} files to {OUT}")


if __name__ == "__main__":
    main()
