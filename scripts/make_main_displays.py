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

WITH, WITHOUT, REAL, QUIET, BOTH, MANY = "#0b5394", "#1b9e77", "#b84a00", "#5f5f5f", "#7b4a9e", "#4f9bd0"
INK = {WITH: WITH, WITHOUT: "#147a5b", BOTH: BOTH, MANY: "#2a6f9f"}  # the shade for text, dark enough to read
ROWS = {
    "four_groups": "Four simple subtypes",
    "eight_groups": "Eight simple subtypes",
    "linked_groups": "Four subtypes, linked diagnoses",
    "linked_second": "The same, second solution",
    "free_scales": "Many clusters, three dimensions",
    "free_linked3": "The same, extra pairs",
    "free_scales4": "Many clusters, four dimensions",
    "free_linked4": "The same, extra pairs",
    "three_scales": "Three dimensions",
    "three_scales_linked": "Three dimensions, extra pairs",
    "smooth_linked3": "Three dimensions, both additions",
    "four_scales": "Four dimensions",
    "smooth_linked4": "Four dimensions, both additions",
    "hybrid": "Subtypes plus dimensions",
}
ADHD_CHILDREN = 27340
SUBTYPES = ("four_groups", "eight_groups", "linked_groups", "linked_second")
CLUSTERS = ("free_scales", "free_linked3", "free_scales4", "free_linked4")  # an uneven spread that the fit put into many separate places
MORE = ("linked_second", "free_scales4", "free_linked3", "free_linked4", "smooth_linked3", "smooth_linked4")  # steps 48, 51 and 54
SHORT = {"Four": "four_groups", "Eight": "eight_groups", "Linked": "linked_groups", "Second": "linked_second", "ThreeD": "three_scales", "FourD": "four_scales"}
SHORT |= {"Pairs": "three_scales_linked", "FreeThree": "free_scales", "FreeFour": "free_scales4", "ManyThree": "free_linked3", "ManyFour": "free_linked4"}
SHORT |= {"BothThree": "smooth_linked3", "BothFour": "smooth_linked4", "Mixed": "hybrid", "Close": "four_close", "Six": "six_groups"}
WORDS = {3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight"}
GROUPS = {  # the names of the tables, and those of the paper
    "Fewer reported diagnoses": "Fewer reported\ndiagnoses",
    "Developmental and language": "Developmental\nand language",
    "Mental health and behavior": "Mental health\nand behavior",
    "Both kinds": "Developmental\nand mental health",
}
LABELS = {
    "dev_delay": "Developmental delay",
    "intellectual": "Intellectual disability",
    "learning": "Learning disability",
    "heart": "Heart condition",
    "tourette": "Tourette syndrome",
    "epilepsy": "Epilepsy or seizures",
    "down_syndrome": "Down syndrome",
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
    return BOTH if key == "hybrid" else WITH if key in SUBTYPES else MANY if key in CLUSTERS else WITHOUT


def marker(key: str) -> str:
    return "D" if key == "hybrid" else "s" if key in SUBTYPES else "^" if key in CLUSTERS else "o"


def places(keys) -> dict[str, float]:
    """Rows from the top, with a gap and a heading above each kind of model."""
    at, y, before = {}, 0.0, None
    for key in keys:
        y += 1.0 if color(key) == before else 1.0 if before is None else 2.1
        at[key], before = y, color(key)
    return at


def name_rows(ax, at: dict[str, float]) -> None:
    ax.set_yticks(list(at.values()), [ROWS[k] for k in at])
    ax.tick_params(axis="y", length=0)
    names = {WITH: "With subtypes", MANY: "Many small clusters", WITHOUT: "Without subtypes", BOTH: "Subtypes and dimensions"}
    heads = {color(k): k for k in reversed(at)}  # the first row of each kind
    for shade, key in heads.items():
        text = names[shade]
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
    """Diagnosis rates in the four groups of each population: diagnoses down, groups across."""
    model = json.loads((REPO / "site" / "static" / "data" / "model.json").read_text())
    flags = [c["flag"] for c in model["conditions"]]
    labels = {c["flag"]: c["label"] for c in model["conditions"]} | LABELS
    names = ("Fewer\nreported\ndiagnoses", "Develop-\nmental,\nlanguage", "Mental\nhealth,\nbehavior", "Develop-\nmental and\nmental h.")
    table, _ = load_analysis(MAIN_YEARS)
    children = pd.read_csv(TABLES / "children_by_group.csv").groupby("group").children.first()
    sizes = [children["All children"], *(children[g] for g in GROUPS)]
    autism = [{f: float(table[f].mean()) for f in flags}, *(dict(zip(flags, c["rates"], strict=True)) for c in model["classes"])]
    t = pd.read_csv(TABLES / "adhd_profiles.csv")
    t = t.iloc[[int(np.argmin(np.abs(t[["dev_delay", "anxiety"]] - corner).sum(axis=1))) for corner in ((0, 0), (1, 0), (0, 1), (1, 1))]]
    rates = t.drop(columns="share")
    adhd = [dict(rates.mul(t.share, axis=0).sum()), *(dict(x) for _, x in rates.iterrows())]  # the first is the average over the groups
    heads = [f"All\nchildren\n{sizes[0]:,d}", *(f"{n}\n{100 * k / sizes[0]:.0f}%" for n, k in zip(names, sizes[1:], strict=True))]
    heads += [f"All\nchildren\n{ADHD_CHILDREN:,d}", *(f"{n}\n{100 * k:.0f}%" for n, k in zip(names, t.share, strict=True))]
    across = [0, 1.12, 2.12, 3.12, 4.12, 5.55, 6.67, 7.67, 8.67, 9.67]
    rest = [f for f in flags if f not in DEVELOPMENTAL + MENTAL]
    rest.sort(key=lambda f: -sum(c["rates"][flags.index(f)] for c in model["classes"]))
    blocks = (("Developmental and language", DEVELOPMENTAL), ("Mental health and behavior", MENTAL), ("Other diagnoses", rest))
    fig, ax = plt.subplots(figsize=(7.2, 5.4), layout="constrained")
    shade, ticks, y = plt.get_cmap("Greys"), [], 0.0
    for label, block in blocks:
        ax.text(-0.6, y, label, ha="right", va="center", fontweight="bold")
        for flag in block:
            y += 1
            ticks.append((y, labels[flag]))
            for x, by in zip(across, [*autism, *adhd], strict=True):
                rate = by.get(flag)
                if rate is None:
                    ax.text(x, y, "\u2013", ha="center", va="center_baseline", color="#8a8a8a", fontsize=8)
                    continue
                ax.add_patch(plt.Rectangle((x - 0.5, y - 0.5), 1, 1, facecolor=shade(0.85 * rate), edgecolor="white", linewidth=0.8))
                text = "<1" if round(100 * rate) < 1 else f"{100 * rate:.0f}"
                ax.text(x, y, text, ha="center", va="center_baseline", color="white" if rate > 0.72 else "black", fontsize=8)
        y += 1.25
    ax.set(xlim=(-0.55, 10.2), ylim=(y - 0.75, -0.65))
    ax.set_yticks([v for v, _ in ticks], [name for _, name in ticks], va="center_baseline", fontsize=8.4)
    ax.set_xticks(across, heads, fontsize=7)
    ax.xaxis.tick_top()
    ax.tick_params(length=0)
    for x, text in ((2.06, "Autistic children"), (7.61, "Children with ADHD")):
        ax.annotate(text, (x, 1), xycoords=("data", "axes fraction"), xytext=(0, 44), textcoords="offset points", ha="center", fontweight="bold")
    ax.spines[:].set_visible(False)
    save(fig, "profiles")


def added(kind: str) -> pd.DataFrame:
    """The surveys (kind "models") or the checks (kind "checks") of the models added in steps 48, 51 and 54."""
    names = ("two_more", "pairs_and_spread", "smooth_dimensions")
    files = [f"{n}{'_checks' if kind == 'checks' else '_models' if n == 'two_more' else ''}" for n in names]
    return pd.concat([pd.read_csv(TABLES / f"{name}.csv") for name in files])


def by_survey(d: dict) -> pd.DataFrame:
    """One row per simulated survey: which analyses it passed, for every model of the paper and the two of the supplement."""
    first = pd.read_csv(TABLES / "planned_rule.csv").set_index(["data", "replicate"]).four.astype(bool)
    later = pd.read_csv(TABLES / "more_surveys.csv").query("replicate >= 50")
    two = added("models")
    later, two = (t.set_index(["data", "replicate"]) for t in (later, two))

    def passed(t: pd.DataFrame, tag: str) -> pd.Series:
        return (t[[f"{tag} {test}" for test in TESTS]] >= PASS).all(axis=1)

    out = pd.DataFrame(
        {
            "planned": pd.concat([(d["chosen"].loc["partly"] >= PASS).all(axis=1), passed(two, "bic")]),
            "always": pd.concat([(d["scores"].loc["partly"] >= PASS).all(axis=1), passed(two, "four")]),
        }
    )
    later_rule = [(t.rule_k == 4) & passed(t, "four") for t in (later, two)]
    out["rule"] = pd.concat([first, *later_rule])
    whole = pd.concat([later, two[two.index.get_level_values("replicate") >= 50]])
    out["any"] = passed(whole, "rule").astype(float).reindex(out.index)
    ran = out.planned.notna() & out.rule.notna()
    out["path"] = (out.rule.eq(True) & out.planned.eq(False)).astype(float).where(ran)
    out["anypath"] = (out["any"].eq(1) & out.planned.eq(False)).astype(float).where(out["any"].notna())
    return out


def pass_counts(d: dict) -> dict[str, dict[str, tuple[int, int]]]:
    """For each analysis and model, how many surveys passed and how many were run."""
    table = by_survey(d).groupby(level="data").agg(["sum", "count"])
    counts = {which: {k: tuple(int(v) for v in table.loc[k, which]) for k in table.index} for which in ("planned", "always", "rule", "any", "path", "anypath")}
    # The stability rule with any number of groups: 150 newer surveys for the models without subtypes (step 60), the first 50 for the rest.
    new = pd.read_csv(TABLES / "more_stability_surveys.csv")
    passed = ((new.rule_k > 1) & (new[TESTS].fillna(-1) >= PASS).all(axis=1)).groupby(new.data).agg(["sum", "size"])
    return counts | {"stability": counts["any"] | {k: (int(x["sum"]), int(x["size"])) for k, x in passed.iterrows()}}


def four_groups_elsewhere() -> dict[str, dict[str, tuple[int, int]]]:
    """Surveys of the merged diagnoses (step 49) and of children with ADHD (steps 50 and 55) in which four groups passed."""
    smooth = pd.read_csv(TABLES / "adhd_smooth.csv")
    files = {
        "merged": [pd.read_csv(TABLES / "merged_start_four.csv")],
        "adhd": [pd.read_csv(TABLES / "adhd_four.csv"), smooth[smooth.variant == "all"].assign(data="smooth_linked3")],
    }
    out = {}
    for name, tables in files.items():
        t = pd.concat(tables)
        passed = (t[TESTS] >= PASS).all(axis=1).groupby(t.data).agg(["sum", "size"])
        out[name] = {k: (int(r["sum"]), int(r["size"])) for k, r in passed.iterrows() if k in ROWS}
    t = pd.read_csv(TABLES / "adhd_planned.csv")  # the planned analysis in samples of the autism sample's size
    passed = (t[[f"bic {x}" for x in TESTS]].fillna(-1) >= PASS).all(axis=1).groupby(t.data).agg(["sum", "size"])
    out["adhdplanned"] = {k: (int(r["sum"]), int(r["size"])) for k, r in passed.iterrows() if k in ROWS}
    return out | adhd_same_size(out["adhdplanned"])


def adhd_same_size(planned: dict) -> dict[str, dict[str, tuple[int, int]]]:
    """Samples of children with ADHD (pilot of step 61): the stability rule, and the BIC rule with the surveys of step 55 added."""
    path = TABLES / "adhd_same_size.csv"
    if not path.exists():
        return {}
    t = pd.read_csv(path).query("data != 'real'")
    found = {}
    for tag in ("rule", "bic"):
        passed = (t[[f"{tag} {x}" for x in TESTS]].fillna(-1) >= PASS).all(axis=1)
        if tag == "rule":
            passed &= t.rule_k > 1
        ran = t[f"{tag}_k"].notna()
        found[tag] = {k: (int(v["sum"]), int(v["size"])) for k, v in passed[ran].groupby(t.data[ran]).agg(["sum", "size"]).iterrows()}
    both = {k: tuple(a + b for a, b in zip(v, planned.get(k, (0, 0)), strict=True)) for k, v in found["bic"].items()}
    return {"adhdrule": found["rule"], "adhdplanned": both}


def real_adhd_samples(tag: str) -> tuple[int, int]:
    """Random samples of the real children with ADHD, as large as the autism sample: how many passed, of how many."""
    t = pd.read_csv(TABLES / "adhd_same_size.csv").query("data == 'real'")
    if tag == "bic":
        t = pd.concat([t, pd.read_csv(TABLES / "adhd_real_planned.csv")])
    return int((t[[f"{tag} {x}" for x in TESTS]].fillna(-1) >= PASS).all(axis=1).sum()), len(t)


def figure_passes(d: dict) -> None:
    """The main result: how often simulated surveys pass, by population, rule and model; and one figure of all models for the supplement."""
    counts = pass_counts(d) | four_groups_elsewhere()
    share = {tag: f"{100 * np.divide(*real_adhd_samples(tag)):.0f}% passed" for tag in ("rule", "bic")}
    panels = [
        ("stability", "Autism,\nstability rule", "passed"),
        ("planned", "Autism,\nBIC rule", "failed"),
        ("adhdrule", "ADHD,\nstability rule", share["rule"]),
        ("adhdplanned", "ADHD,\nBIC rule", share["bic"]),
    ]
    draw_passes("passes", counts, [k for k in ROWS if color(k) in (WITH, WITHOUT)], panels, (7.2, 3.3))
    everything = (("stability", "Stability\nrule", "passed"), ("planned", "BIC\nrule", "failed"), ("always", "Always four\ngroups", "passed"))
    draw_passes("passes_all", counts, ROWS, everything, (6.4, 4.3))


def draw_passes(name: str, counts: dict, rows, panels, size: tuple[float, float]) -> None:
    at = places(rows)
    fig, axes = plt.subplots(1, len(panels), figsize=size, sharey=True, layout="constrained")
    fig.get_layout_engine().set(wspace=0.03)
    for i, (ax, (which, title, real)) in enumerate(zip(axes, panels, strict=True)):
        for key, y in at.items():
            if key not in counts[which]:
                ax.text(50, y, "not run", ha="center", va="center", fontsize=7, color="#8a8a8a")
                continue
            x, n = counts[which][key]
            low, high = wilson(x, n)
            ax.plot([low, high], [y, y], color=color(key), linewidth=1.5, solid_capstyle="butt")
            ax.plot(100 * x / n, y, marker(key), color=color(key), markersize=4.4)
            right = high < 78
            ax.annotate(
                f"{100 * x / n:.0f}",
                (high if right else low, y),
                xytext=(4 if right else -4, 0),
                textcoords="offset points",
                va="center",
                ha="left" if right else "right",
                fontsize=8,
            )
        ax.set(xlim=(-7, 107), xticks=[0, 50, 100], ylim=(max(at.values()) + 0.6, -0.35))
        ax.set_title(f"({'abcd'[i]}) {title}", loc="left", fontweight="bold", pad=20, fontsize=8.4)
        ax.text(0, 1.03, f"Real: {real}", transform=ax.transAxes, color=REAL, va="bottom", fontsize=8.2)
        ax.grid(axis="x", color="#e2e2e2", linewidth=0.6)
        ax.set_axisbelow(True)
    fig.supxlabel("Percentage of simulated surveys in which the groups replicated", fontsize=9)
    name_rows(axes[0], at)
    save(fig, name)


SIZE_ROWS = {
    "four_groups": "Four simple subtypes",
    "eight_groups": "Eight simple subtypes",
    "linked_groups": "Linked subtypes",
    "free_linked3": "Many clusters",
    "three_scales": "Three dimensions",
    "smooth_linked4": "Four dimensions,\nboth additions",
}


def size_counts(d: dict) -> pd.DataFrame:
    """Percentage passing by model, analysis and number of children; the size of the real survey comes from the main simulation."""
    t = pd.read_csv(TABLES / "sample_size.csv")
    parts = {tag: (t[[f"{tag} {x}" for x in TESTS]] >= PASS).all(axis=1).groupby([t.model, t.children]).agg(["sum", "size"]) for tag in ("bic", "four")}
    out = pd.concat(parts, names=["analysis"]).reset_index()
    main, names = pass_counts(d), {"bic": "planned", "four": "always"}
    more = [{"analysis": a, "model": m, "children": 8891, "sum": main[w][m][0], "size": main[w][m][1]} for a, w in names.items() for m in SIZE_ROWS]
    out = pd.concat([out, pd.DataFrame(more)]).sort_values(["analysis", "model", "children"])
    return out.assign(percent=100 * out["sum"] / out["size"])


def figure_sizes(d: dict) -> None:
    """How the pass rate changes with the number of children."""
    t = size_counts(d)
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.1), sharey=True, layout="constrained")
    fig.get_layout_engine().set(wspace=0.08)
    for ax, (tag, title) in zip(axes, (("bic", "(a) BIC rule"), ("four", "(b) Always four groups")), strict=True):
        ends = {}
        for m in SIZE_ROWS:
            one = t[(t.analysis == tag) & (t.model == m)]
            style = "--" if m in ("eight_groups", "smooth_linked4") else ":" if m == "linked_groups" else "-"
            ax.plot(one.children, one.percent, linestyle=style, marker=marker(m), color=color(m), linewidth=1.5, markersize=4.2)
            ends[m] = float(one.percent.iloc[-1])
        at, last = {}, -np.inf
        for m in sorted(ends, key=ends.get):  # labels from the bottom, never closer than their height
            at[m] = max(ends[m], last + (13 if "\n" in SIZE_ROWS[m] else 8.5))
            last = at[m]
        above = 110.0
        for m in reversed(at):  # and back down from the top where they ran past it
            at[m] = min(at[m], above - 8.5)
            above = at[m]
        for m, y in at.items():
            ax.annotate(SIZE_ROWS[m], (20000, ends[m]), xytext=(23500, y), va="center", fontsize=7.8, color=INK[color(m)], annotation_clip=False)
        ax.axvline(8891, color=REAL, linewidth=0.9, zorder=0.5)
        ax.set_xscale("log")
        ax.set(xlim=(430, 22000), ylim=(-3, 104), xlabel="Children in the survey")
        ax.set_xticks([500, 1000, 2000, 4000, 8891, 20000], ["500", "1,000", "2,000", "4,000", "8,891", "20,000"], fontsize=7.6)
        ax.minorticks_off()
        ax.set_title(title, loc="left", fontweight="bold")
        ax.grid(axis="y", color="#e2e2e2", linewidth=0.6)
        ax.set_axisbelow(True)
    axes[0].set_ylabel("% of surveys that passed")
    save(fig, "sizes")


def strength_counts(d: dict) -> pd.DataFrame:
    """Surveys passed with always four groups, by how distinct the subtypes or how strong the dimensions are (step 59); 1 is the model as fitted."""
    t = pd.read_csv(TABLES / "strength.csv")
    t["passed"] = (t[[f"four {x}" for x in TESTS]].fillna(-1) >= PASS).all(axis=1)
    rows = [(m, float(s), int(g.passed.sum()), len(g)) for (m, s), g in t.groupby(["model", "strength"])]
    rows += [(m, 1.0, *pass_counts(d)["always"][m]) for m in t.model.unique()]
    return pd.DataFrame(rows, columns=["model", "strength", "passed", "surveys"]).sort_values(["model", "strength"])


def figure_strength(d: dict) -> None:
    """How the pass rate changes as subtypes become more distinct, or dimensions stronger."""
    t, names = (
        strength_counts(d),
        {"four_groups": "Four simple\nsubtypes", "linked_groups": "Four linked\nsubtypes", "three_scales": "Three dimensions,\nno subtypes"},
    )
    fig, axes = plt.subplots(1, 3, figsize=(6.6, 2.5), sharey=True, layout="constrained")
    for ax, (m, title) in zip(axes, names.items(), strict=True):
        one = t[t.model == m]
        ends = np.array([wilson(x, n) for x, n in zip(one.passed, one.surveys, strict=True)])
        ax.fill_between(one.strength, ends[:, 0], ends[:, 1], color=color(m), alpha=0.18, linewidth=0)
        ax.plot(one.strength, 100 * one.passed / one.surveys, marker=marker(m), color=color(m), linewidth=1.5, markersize=4.2)
        ax.axvline(1, color=REAL, linewidth=0.9, zorder=0.5)
        ax.set(xlim=(0.55, 1.45), ylim=(-3, 104), xticks=[0.6, 0.8, 1.0, 1.2, 1.4])
        ax.set_title(title, loc="left", fontweight="bold", color=INK[color(m)], fontsize=8.6)
        ax.grid(axis="y", color="#e2e2e2", linewidth=0.6)
        ax.set_axisbelow(True)
    axes[0].set_ylabel("% of surveys that passed")
    fig.supxlabel("Strength (1 is the model fitted to the real children)", fontsize=9)
    save(fig, "strength")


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


def distances(scores: np.ndarray, real: np.ndarray) -> tuple[np.ndarray, float]:
    """How far each survey, and the real one, lies from the average of the surveys (Mahalanobis distance)."""
    middle, inverse = scores.mean(axis=0), np.linalg.inv(np.cov(scores.T))
    away, own = scores - middle, real - middle
    return np.sqrt(np.einsum("ij,jk,ik->i", away, inverse, away)), float(np.sqrt(own @ inverse @ own))


def checks(d: dict) -> dict[str, dict[str, tuple[np.ndarray, float, bool]]]:
    """For each comparison and model: the surveys' values, the real survey's, and whether only high values count as far out."""
    two = added("checks").set_index(["data", "replicate"])
    four = added("models").set_index(["data", "replicate"])[[f"four {t}" for t in TESTS]]
    longer = pd.read_csv(TABLES / "longer_checks.csv").set_index("data")  # surveys 51 to 200 where the first 50 left the verdict close
    real_gap = float(d["gaps"].loc["real", "eight"].iloc[0])
    out: dict[str, dict] = {"four": {}, "eight": {}, "gap": {}, "bunching": {}}
    for key in (*ROWS, "four_close", "six_groups"):
        new = key in MORE
        at_four = four.loc[key] if new else d["scores"].loc[("partly", key)]
        at_eight = two.loc[key, ["eight Years", "eight 2025"]] if new else d["eight"].loc[("partly", key)]
        out["four"][key] = (*distances(at_four.to_numpy(float), d["real_four"]), True)
        out["eight"][key] = (*distances(at_eight.to_numpy(float), d["real"][["Years", "2025"]].to_numpy(float)), True)
        gap, bunching = (two.loc[key, "gap"], two.loc[key, "bunching"]) if new else (d["gaps"].loc[key, "eight"], d["bunching"].loc[key])
        if key in longer.index:
            gap, bunching = pd.concat([gap, longer.loc[key, "gap"]]), pd.concat([bunching, longer.loc[key, "bunching"]])
        out["gap"][key] = (gap.to_numpy(float), real_gap, False)
        out["bunching"][key] = (bunching.to_numpy(float), d["bunching_real"], False)
    return out


def tail(values: np.ndarray, real: float, upper: bool) -> tuple[int, int, bool]:
    """Surveys as extreme as the real one, surveys run, and whether that rules the model out (5%, or 2.5% on the nearer side)."""
    high = int((values >= real - 1e-9).sum())
    count = high if upper else min(high, int((values <= real + 1e-9).sum()))
    return count, len(values), count / len(values) < (0.05 if upper else 0.025)


def figure_checks(d: dict) -> None:
    """Four comparisons of the real survey with surveys from every model."""
    found, at = checks(d), places(ROWS)
    panels = (
        ("four", "A. Scores,\nfour groups", "Distance from the\nmodel's average"),
        ("eight", "B. Scores,\neight groups", "Distance from the\nmodel's average"),
        ("gap", "C. Eight groups or\nthree dimensions", "BIC, groups\nminus dimensions"),
        ("bunching", "D. Bunching", "Bunching\nscore"),
    )
    rng = np.random.default_rng(0)
    fig, axes = plt.subplots(1, 4, figsize=(7.2, 4.4), sharey=True, layout="constrained")
    fig.get_layout_engine().set(wspace=0.04)
    for ax, (which, title, label) in zip(axes, panels, strict=True):
        for key, y in at.items():
            values, real, upper = found[which][key]
            count, n, out = tail(values, real, upper)
            shown = values if n <= 100 else values[:100]
            ax.plot(shown, y + rng.uniform(-0.24, 0.24, len(shown)), marker(key), color=color(key), alpha=0.4, markersize=2.4, markeredgewidth=0)
            ax.plot([real] * 2, [y - 0.4, y + 0.4], color=REAL, linewidth=2.0, zorder=3)
            ax.annotate(
                f"{count} of {n}",
                (1.01, y),
                xycoords=("axes fraction", "data"),
                ha="left",
                va="center",
                fontsize=7,
                fontweight="bold" if out else "normal",
                color="black" if out else QUIET,
            )
        ax.set(ylim=(max(at.values()) + 0.6, -0.35))
        ax.set_title(title, loc="left", fontweight="bold", fontsize=8.5)
        ax.set_xlabel(label, fontsize=8)
        if which in ("four", "eight"):
            ax.set_xlim(left=-0.3)
        ax.grid(axis="x", color="#e2e2e2", linewidth=0.6)
        ax.set_axisbelow(True)
    axes[2].set_xticks([0, 500, 1000])
    name_rows(axes[0], at)
    save(fig, "checks")


# ---------------------------------------------------------------- tables


RACES = {
    "Asian, non-Hispanic": "Asian",
    "Black, non-Hispanic": "Black",
    "Hispanic": "Hispanic",
    "White, non-Hispanic": "White",
    "Other or more than one race, non-Hispanic": "Other or more than one race",
}
INCOMES = {
    "Below 100% of the poverty line": "Below the federal poverty line",
    "100% to 199%": "100\\% to 199\\% of the line",
    "200% to 399%": "200\\% to 399\\%",
    "400% or more": "400\\% or more",
}
ADHD_FIVE = {  # step 63 numbers the groups; the names describe their profiles
    "Group 3": "Fewer reported",
    "Group 0": "Anxiety and depression",
    "Group 4": "Developmental",
    "Group 1": "Developmental and mental health",
    "Group 2": "Developmental with intellectual disability",
}


def adhd_flow() -> dict[str, tuple[int, int]]:
    """Children with ADHD who had never been told of autism, and those with every answer, in 2016 to 2024 and in 2025."""
    t = pd.read_csv(TABLES / "adhd_sample.csv").set_index("year")
    parts = {"main": t.loc[2016:2024].sum(), "new": t.loc[2025]}
    return {k: (int(v["never told autism"]), int(v["all answered"])) for k, v in parts.items()}


def table_children() -> str:
    """The children of the two populations side by side; percentages and means are weighted."""
    basic, more = pd.read_csv(TABLES / "children_by_group.csv"), pd.read_csv(TABLES / "sample_by_group.csv")
    a = basic[basic.group == "All children"].set_index("trait").share
    a = pd.concat([a, more[(more.group == "All children")].set_index("level").share])
    d = pd.read_csv(TABLES / "adhd_by_group.csv").query("group == 'All children'").set_index("trait").share
    flow, autism = adhd_flow(), {"main": (9710, 8891), "new": (1660, 1505)}

    def percent(label: str, one: str, two: str | None = None) -> str:
        return f"{label} & {100 * a[one]:.0f} & {100 * d[two or one]:.0f} \\\\"

    body = ["Surveyed in 2016 to 2024 & & \\\\"]
    body += [
        f"\\quad {w} & {x:,d} & {y:,d} \\\\"
        for w, x, y in (("Met the criteria", autism["main"][0], flow["main"][0]), ("Had an answer for every diagnosis", autism["main"][1], flow["main"][1]))
    ]
    body += [f"Surveyed in 2025, with an answer for every diagnosis & {autism['new'][1]:,d} & {flow['new'][1]:,d} \\\\", "\\addlinespace"]
    body += [
        f"Age in years, mean & {a['Mean age']:.1f} & {d['Mean age']:.1f} \\\\",
        percent("Boys, \\%", "Boys"),
        f"Other diagnoses, mean number$^{{a}}$ & {a['Mean number of the 18 diagnoses']:.1f} & {d['Mean number of the 17 diagnoses']:.1f} \\\\",
        "\\addlinespace",
        "Condition as rated by the parent, \\% & & \\\\",
        *(percent(f"\\quad {w.capitalize()}", f"Autism rated {w}", f"ADHD rated {w}") for w in ("mild", "moderate", "severe")),
    ]
    for title, levels in (("Race and ethnicity", RACES), ("Household income", INCOMES)):
        body += ["\\addlinespace", f"{title}, \\% & & \\\\", *(percent(f"\\quad {shown}", level) for level, shown in levels.items())]
    return simple_table("lcc", [" & Autistic children & Children with ADHD \\\\"], body)


def supp_adhd_groups() -> tuple[str, str]:
    """The five groups that the stability rule chose in children with ADHD: who they are, and their diagnoses."""
    t = pd.read_csv(TABLES / "adhd_by_group.csv")
    names = ["All children", *ADHD_FIVE]
    v, n = t.set_index(["trait", "group"]).share, t.groupby("group").children.first()

    def row(label: str, trait: str, form: str = "p") -> str:
        cells = [f"{100 * v[trait, g]:.0f}" if form == "p" else f"{v[trait, g]:.1f}" for g in names]
        return f"{label} & " + " & ".join(cells) + " \\\\"

    body = ["Children in the sample, number & " + " & ".join(f"{n[g]:,d}" for g in names) + " \\\\"]
    body += [
        row("Share of US children with ADHD, \\%", "Share of US children with ADHD"),
        row("Other diagnoses out of 17, mean", "Mean number of the 17 diagnoses", "m"),
    ]
    body += [row("Age in years, mean", "Mean age", "m"), row("Boys, \\%", "Boys"), row("Takes medicine for ADHD, \\%", "Takes medicine for ADHD")]
    blank = " & " * len(names) + " \\\\"
    body += [
        "\\addlinespace",
        "ADHD as rated by the parent, \\%" + blank,
        *(row(f"\\quad {w.capitalize()}", f"ADHD rated {w}") for w in ("mild", "moderate", "severe")),
    ]
    for title, levels in (("Race and ethnicity", RACES), ("Household income", INCOMES)):
        body += ["\\addlinespace", f"{title}, \\%" + blank, *(row(f"\\quad {shown}", level) for level, shown in levels.items())]
    head = [" & All children & " + " & ".join(ADHD_FIVE.values()) + " \\\\"]
    columns = "l>{\\centering\\arraybackslash}p{1.5cm}" + ">{\\centering\\arraybackslash}p{2.3cm}" * 5
    who = simple_table(columns, head, body)

    p = pd.read_csv(TABLES / "adhd_group_profiles.csv").query("groups == 5").set_index("group")
    order = [int(g.split()[1]) for g in ADHD_FIVE]
    lines = ["Share of the children, \\% & " + " & ".join(f"{100 * p.share[g]:.0f}" for g in order) + " \\\\", "\\addlinespace"]
    for flag in (c for c in p.columns if c not in ("groups", "share")):
        cells = ["$<$1" if 100 * p.loc[g, flag] < 0.5 else f"{100 * p.loc[g, flag]:.0f}" for g in order]
        lines.append(f"{LABELS.get(flag, flag.replace('_', ' ').capitalize())} & " + " & ".join(cells) + " \\\\")
    what = simple_table("l" + ">{\\centering\\arraybackslash}p{2.3cm}" * 5, [" & " + " & ".join(ADHD_FIVE.values()) + " \\\\"], lines)
    return who, what


def model_bic() -> tuple[str, dict]:
    """BIC of the models with and without subtypes in both populations, fitted by the code of the known-truth trial (step 63)."""
    t = pd.read_csv(TABLES / "real_model_bic.csv")
    wide = t.pivot(index=["kind", "model"], columns="population", values="bic")
    best = wide.min()
    names = {
        "linked_groups": "Four linked subtypes",
        "three_scales": "Three dimensions",
        "four_scales": "Four dimensions",
        "three_scales_linked": "Three dimensions, extra pairs",
    }
    body, macros = [], {}
    for kind, title in (("with", "With subtypes"), ("without", "Without subtypes")):
        body.append(f"\\emph{{{title}}} & & & & \\\\")
        for m in ([f"{k} groups" for k in range(2, 13)] + ["linked_groups"]) if kind == "with" else ["three_scales", "four_scales", "three_scales_linked"]:
            r = wide.loc[kind, m]
            cells = " & ".join(f"{r[p]:,.0f} & {r[p] - best[p]:,.0f}" for p in ("autism", "adhd"))
            shown = names.get(m) or f"{m.split()[0]} simple subtypes"
            body.append(f"\\quad {shown} & {cells} \\\\")
    low = t.groupby(["population", "kind"]).bic.min()
    for p, tag in (("autism", "Autism"), ("adhd", "Adhd")):
        macros[f"FitLead{tag}"] = f"{low[p, 'with'] - low[p, 'without']:.0f}"
    head = [
        " & \\multicolumn{2}{c}{Autistic children} & \\multicolumn{2}{c}{Children with ADHD} \\\\",
        "\\cmidrule(lr){2-3}\\cmidrule(lr){4-5}",
        "Model & BIC & Above lowest & BIC & Above lowest \\\\",
    ]
    return simple_table("lrrrr", head, body), macros


def supp_children_groups() -> str:
    """Characteristics of the autistic children, all and by group; percentages and means are weighted."""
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
    """The four tests: the two models, and the real scores in both populations under both rules."""
    checks = pd.read_csv(TABLES / "checks_by_k.csv").set_index("K")[["held-out years", "2025 forward test", "age 6-11 refit", "age 12-17 refit"]]
    adhd = pd.read_csv(TABLES / "adhd_real.csv").iloc[0]
    columns = [checks.loc[4].to_numpy(), checks.loc[8].to_numpy(), *(adhd[[f"{tag} {x}" for x in TESTS]].to_numpy(float) for tag in ("rule", "bic"))]
    what = (
        ("Across years", "2016 to 2021", "2022 to 2024", "2022 to 2024"),
        ("New children", "2016 to 2024", "2025", "2025"),
        ("Ages 6 to 11$^{a}$", "all ages", "ages 6 to 11", "ages 6 to 11"),
        ("Ages 12 to 17$^{a}$", "all ages", "ages 12 to 17", "ages 12 to 17"),
    )

    def cell(score: float) -> str:
        return f"{score:.2f}" if score >= PASS else f"\\textit{{{score:.2f}}}$^{{*}}$"

    body = [" & ".join([*names, *(cell(c[i]) for c in columns)]) + " \\\\" for i, names in enumerate(what)]
    passed = ["yes" if (c >= PASS).all() else "no" for c in columns]
    body += ["\\addlinespace", "\\multicolumn{4}{l}{Replicated in all four tests?} & " + " & ".join(passed) + " \\\\"]
    head = [
        " & \\multicolumn{2}{c}{Children each model was built from} & Children & \\multicolumn{2}{c}{Autism} & \\multicolumn{2}{c}{ADHD} \\\\",
        "\\cmidrule(lr){2-3}\\cmidrule(lr){5-6}\\cmidrule(lr){7-8}",
        " & First & Second & sorted & Stability rule: & BIC rule: & Stability rule: & BIC rule: \\\\",
        "Test & model & model & by both & four groups & eight groups & " + f"{WORDS[int(adhd.rule_k)]} groups & {WORDS[int(adhd.bic_k)]} groups \\\\",
    ]
    return simple_table("llllcccc", head, body)


def table_models(d: dict) -> str:
    """How the real survey compares with each model: the checks of the figure that it fails, BIC and prediction, the last against four dimensions."""
    bic, held = best_fits().bic, pd.read_csv(TABLES / "heldout_exact.csv").set_index(["scored on", "model"])
    fit = {
        "four_groups": "classes_4",
        "eight_groups": "classes_8",
        "linked_groups": "linked_Four",
        "three_scales": "scales_3",
        "four_scales": "scales_4",
        "three_scales_linked": "linked_3",
        "hybrid": "hybrid_4_2",
    }
    value = {key: round(bic[name]) for key, name in fit.items()}
    second = json.loads((TABLES / "two_more_models.json").read_text())["linked"]
    value["linked_second"] = round(bic["linked_Four"] + 2 * (second["best"] - second["second"]))
    letters, found = dict(zip(("four", "eight", "gap", "bunching"), "ABCD", strict=True)), checks(d)

    def verdict(kind: str, key: str) -> str:  # worse or better only beyond two standard errors
        r = held.loc[(kind, key)]
        away = -r.minus_four_scales
        return "similar" if abs(away) < 2 * r.se_four_scales else "worse" if away > 0 else "better"

    kinds = list(dict.fromkeys(held.index.get_level_values(0)))
    new = pd.read_csv(TABLES / "pairs_and_spread_prediction.csv").query("against == 'four_scales'")
    new = new.rename(columns={"difference": "minus_four_scales", "se": "se_four_scales"}).set_index(["scored on", "model"])
    held = pd.concat([held, new[["minus_four_scales", "se_four_scales"]]])
    body = ["\\emph{With subtypes} & & & & & \\\\"]
    for key, name in ROWS.items():
        kind = {CLUSTERS[0]: "Many small clusters", "three_scales": "Without subtypes", "hybrid": "Subtypes and dimensions"}.get(key)
        if kind:
            body += ["\\addlinespace", f"\\emph{{{kind}}} & & & & & \\\\"]
        failed = [letter for which, letter in letters.items() if tail(*found[which][key])[2]]
        cells = [f"\\quad {name}", ", ".join(failed) or "none"]
        cells.append(f"{value[key] - min(value.values()):,d}" if key in value else "--")
        cells += ["reference"] * 3 if key == "four_scales" else [verdict(k, key) if (k, key) in held.index else "--" for k in kinds]
        body.append(" & ".join(cells) + " \\\\")
    head = [
        " & Comparisons failed & BIC above & \\multicolumn{3}{c}{Prediction of other children,$^{c}$ against four dimensions} \\\\",
        "\\cmidrule(lr){4-6}",
        "Model & (Figure~\\ref{S:features})$^{a}$ & the best$^{b}$ & Random fifths & 2022 to 2024 & 2025 \\\\",
    ]
    return simple_table("lccccc", head, body)


def numbers_of_checks(d: dict) -> dict[str, object]:
    """Counts and ranges for the text: passes by model and kind, the route of the real survey, and the checks."""
    counts, found, v = pass_counts(d), checks(d), {}
    tags = {"planned": "BicPct", "always": "AlwaysPct", "rule": "RulePct", "any": "AnyPct", "path": "PathPct", "anypath": "AnyPathPct"}
    plain = [k for k in ROWS if k not in (*SUBTYPES, *CLUSTERS, "hybrid")]
    bell = [k for k in plain if not k.startswith("smooth")]
    kinds = {
        "None": plain,
        "Bell": bell,
        "With": [*SUBTYPES, "four_close", "six_groups"],
        "WithAll": [*SUBTYPES, "four_close", "six_groups", "hybrid"],
        "Many": list(CLUSTERS),
        "BothAdded": ["smooth_linked3", "smooth_linked4"],
        "LinkedBoth": ["linked_groups", "linked_second"],
    }
    for which, tag in tags.items():
        share = {k: round(100 * x / n) for k, (x, n) in counts[which].items() if n}
        for kind, keys in kinds.items():
            values = [share[k] for k in keys if k in share]
            v[f"{tag}{kind}Low"], v[f"{tag}{kind}High"] = min(values), max(values)
        for name, key in {n: SHORT[n] for n in ("Second", "FreeFour", "Mixed", "ManyThree", "ManyFour", "BothThree", "BothFour")}.items():
            v[f"{tag}{name}"] = share.get(key, "??")
        v[f"{tag}EightSimple"] = share["eight_groups"]
    # A pass cannot be more than certain with subtypes, so 1 / (share without) bounds how much more likely it is with them.
    without = [counts["always"][k][0] / counts["always"][k][1] for k in plain if counts["always"][k][1]]
    v["BoundLow"], v["BoundHigh"] = f"{1 / max(without):.1f}", f"{1 / min(without):.1f}"
    for which, tag in (("four", "CheckFour"), ("eight", "CheckEight"), ("gap", "CheckGap"), ("bunching", "CheckBunch")):
        for name, key in SHORT.items():
            v[f"{tag}{name}"], v[f"{tag}{name}Of"], _ = tail(*found[which][key])
            if which == "gap":
                values = found[which][key][0]
                v[f"Gap{name}Low"], v[f"Gap{name}High"] = (f"{x:,.0f}".replace("-", "$-$") for x in (values.min(), values.max()))
    two = added("models").set_index("data")
    seventy = [int((d["lowest"].loc[("partly", k)] >= 0.70).sum()) for k in plain if k not in MORE]
    seventy += [int((two.loc[k, [f"four {t}" for t in TESTS]] >= 0.70).all(axis=1).sum()) for k in plain if k in MORE]
    v["SeventyNoneLow"], v["SeventyNoneHigh"] = min(seventy), max(seventy)
    v["SeventyBothThree"] = int((two.loc["smooth_linked3", [f"four {t}" for t in TESTS]] >= 0.70).all(axis=1).sum())
    refits = pd.read_csv(TABLES / "linked_refits.csv").set_index("test")
    for test, name in zip(TESTS, ("Years", "New", "Young", "Old"), strict=True):
        v[f"Refit{name}"], v[f"RefitClose{name}"] = (f"{refits.loc[test, c]:.2f}" for c in ("best", "closest"))
    other = [int(d["four"][("shared", k)]) for k in bell if ("shared", k) in d["four"]]
    other += [int(d["separate"][k]) for k in bell if k in d["separate"]]
    v["DesignLow"], v["DesignHigh"] = min(other), max(other)
    bic = best_fits().bic
    v["LinkedBehindThree"] = f"{bic['linked_Four'] - bic['scales_3']:.0f}"
    widths = pd.read_csv(TABLES / "pairs_and_spread_settings.csv")
    for key, name in (("free_linked3", "Three"), ("free_linked4", "Four")):
        w = widths[widths.model == key]
        v[f"BothWidth{name}"] = f"{w.loc[(w['median'] - w.real).abs().idxmin(), 'setting']:g}"
    v["GapReal"] = f"{d['gaps'].loc['real', 'eight'].iloc[0]:.0f}"
    more = json.loads((TABLES / "two_more_models.json").read_text())
    points = more["points_for_90"]
    v["PointsThreeLow"], v["PointsThreeHigh"] = min(points["free_scales"]), max(points["free_scales"])
    v["PointsFourLow"], v["PointsFourHigh"] = min(points["free_scales4"]), max(points["free_scales4"])
    v["HeaviestThree"], v["HeaviestFour"] = (f"{100 * max(more['heaviest'][k]):.0f}" for k in ("free_scales", "free_scales4"))
    return v


def supp_two_more(d: dict) -> str:
    """Passes and checks of the models of steps 48, 51 and 54."""
    counts, found = pass_counts(d), checks(d)
    lines = {
        "planned": "Planned analysis",
        "always": "Always four groups",
        "rule": "Stability rule",
        "any": "Stability rule, any number",
        "path": "Course of the real survey",
        "anypath": "The same, any number",
    }
    body = ["\\emph{Surveys that passed} & & & & & & \\\\"]
    body += [f"\\quad {name} & " + " & ".join("{} of {}".format(*counts[which][k]) for k in MORE) + " \\\\" for which, name in lines.items()]
    scores = added("models").set_index("data")[[f"four {t}" for t in TESTS]]
    strict = [int((scores.loc[k] >= 0.70).all(axis=1).sum()) for k in MORE]
    body.insert(3, "\\quad The same, threshold 0.70 & " + " & ".join(f"{n} of 100" for n in strict) + " \\\\")
    body += ["\\addlinespace", "\\emph{Surveys as extreme as the real children} & & & & & & \\\\"]
    names = {
        "four": "A. Scores, four groups",
        "eight": "B. Scores, eight groups",
        "gap": "C. BIC, eight groups minus three dimensions",
        "bunching": "D. Bunching",
    }
    for which, name in names.items():
        cells = []
        for k in MORE:
            values, real, upper = found[which][k]
            count, n, _ = tail(values, real, upper)
            cells.append(f"{count} of {n}" + ("" if upper else f" ({values.min():,.0f} to {values.max():,.0f})"))
        body.append(f"\\quad {name} & " + " & ".join(cells) + " \\\\")
    head = [
        " & Linked & \\multicolumn{3}{c}{Many small clusters} & \\multicolumn{2}{c}{Both additions, smooth} \\\\",
        "\\cmidrule(lr){3-5}\\cmidrule(lr){6-7}",
        " & diagnoses, & Four & Three, & Four, & Three & Four \\\\",
        " & second solution & dimensions & extra pairs & extra pairs & dimensions & dimensions \\\\",
    ]
    return simple_table("lcccccc", head, body)


def supp_both_predict() -> str:
    """Left-out children: the two models with an uneven spread that were scored, against the models of step 44."""
    table = pd.read_csv(TABLES / "pairs_and_spread_prediction.csv").set_index(["against", "scored on", "model"])
    names = {"linked_groups": "Subtypes with linked diagnoses", **{k: ROWS[k] for k in ("three_scales", "three_scales_linked", "four_scales")}}
    scored = ("partly shared, five folds", "2022 to 2024", "2025")

    def cell(against: str, where: str, model: str) -> str:
        r = table.loc[(against, where, model)]
        return f"{r.difference:+.0f} ({r.se:.0f})".replace("-", "$-$").replace("+", "${+}$")

    body = [" & ".join([name, *(cell(key, w, m) for m in ("free_linked3", "free_scales") for w in scored)]) + " \\\\" for key, name in names.items()]
    head = [
        " & \\multicolumn{3}{c}{Many clusters, extra pairs} & \\multicolumn{3}{c}{Many clusters} \\\\",
        "\\cmidrule(lr){2-4}\\cmidrule(lr){5-7}",
        "Compared with & Five folds & 2022--24 & 2025 & Five folds & 2022--24 & 2025 \\\\",
    ]
    return simple_table("lcccccc", head, body)


def supp_course(d: dict) -> str:
    """How often surveys from every model failed the planned analysis, passed under the stability rule, and did both."""
    counts = pass_counts(d)
    names = {}
    for key, name in ROWS.items():
        names[key] = "Linked diagnoses, second solution" if key == "linked_second" else name
        if key == "eight_groups":
            names |= {"six_groups": "Six simple subtypes", "four_close": "Four simple subtypes, closer together"}
    body = []
    for key, name in names.items():
        (planned, n), (rule, m), (path, k) = (counts[w][key] for w in ("planned", "rule", "path"))
        loose, few = counts["anypath"].get(key, (0, 0))
        if key in (CLUSTERS[0], "three_scales", "hybrid"):
            body.append("\\addlinespace")
        body.append(f"{name} & {n - planned} of {n} & {rule} of {m} & {path} of {k} & {f'{loose} of {few}' if few else '--'} \\\\")
    head = [
        " & Failed planned & Passed & & Both, with any \\\\",
        "Generating model & analysis & stability rule & Both & number of groups \\\\",
    ]
    return simple_table("lcccc", head, body)


def main() -> None:
    plt.rcParams.update(STYLE)
    d = load()
    figure_idea()
    figure_profiles()
    figure_passes(d)
    figure_sizes(d)
    figure_strength(d)
    away = figure_same_groups()
    figure_checks(d)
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
        **numbers_of_checks(d),
        **{
            f"Strength{tag}{word}": f"{int(x)}"
            for (m, s), x in strength_counts(d).set_index(["model", "strength"]).passed.items()
            for tag, word in [
                (
                    {"four_groups": "Four", "linked_groups": "Linked", "three_scales": "Three"}[m],
                    {0.6: "A", 0.7: "B", 0.8: "C", 0.9: "D", 1.0: "E", 1.2: "F", 1.4: "G"}[s],
                )
            ]
        },
    }
    who, what = supp_adhd_groups()
    bic_table, bic_macros = model_bic()
    flow = adhd_flow()
    macros |= bic_macros | {"AdhdMet": f"{flow['main'][0]:,d}", "AdhdBlank": f"{flow['main'][0] - flow['main'][1]:,d}", "AdhdNewMet": f"{flow['new'][0]:,d}"}
    files = {
        "table_children": table_children(),
        "supp_children_groups": supp_children_groups(),
        "supp_adhd_who": who,
        "supp_adhd_five": what,
        "supp_model_bic": bic_table,
        "table_tests": table_tests(),
        "table_models": table_models(d),
        "supp_two_more": supp_two_more(d),
        "supp_course": supp_course(d),
        "supp_both_predict": supp_both_predict(),
        "display_numbers": "\n".join(
            ["% Generated by scripts/make_main_displays.py. Do not edit by hand.", *(f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in macros.items())]
        ),
    }
    for name, text in files.items():
        (OUT / f"{name}.tex").write_text(text + "\n")
    log(f"wrote 7 figures to {FIGURES} and {len(files)} files to {OUT}")


if __name__ == "__main__":
    main()
