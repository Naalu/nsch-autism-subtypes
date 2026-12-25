"""Tables, numbers and the figure for the planned procedure and the comparisons on equal terms (steps 40 to 42).

Reads reports/tables and writes paper/generated/ and
reports/figures/results/planned_tests.png. It does no analysis beyond counts,
ranges and the interval of a ratio of two counts.

Usage::

    python scripts/make_planned_tables.py
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from _common import REPO, log  # noqa: E402
from make_paper_tables import OUT, TABLES, simple_table, whole  # noqa: E402

FIGURES = REPO / "reports" / "figures" / "results"
PASS = 0.65
TESTS = ["Years", "2025", "Ages 6 to 11", "Ages 12 to 17"]
MODELS = {
    "four_groups": "Four classes",
    "six_groups": "Six classes",
    "eight_groups": "Eight classes",
    "linked_groups": "Four classes, diagnoses linked",
    "three_scales": "Three scales",
    "four_scales": "Four scales",
    "three_scales_linked": "Three scales, diagnoses linked",
    "hybrid": "Four scales with a second cluster",
}
TAG = {
    "four_groups": "Four",
    "six_groups": "Six",
    "eight_groups": "Eight",
    "linked_groups": "Linked",
    "three_scales": "ThreeS",
    "four_scales": "FourS",
    "three_scales_linked": "LinkedS",
    "hybrid": "Hybrid",
}


def ratio(a: int, n: int, b: int, m: int) -> tuple[float, float, float]:
    """(a/n) / (b/m) with a 95% interval on the log scale, 0.5 added to each count."""
    p, q = (a + 0.5) / (n + 1), (b + 0.5) / (m + 1)
    se = np.sqrt(1 / (a + 0.5) - 1 / (n + 1) + 1 / (b + 0.5) - 1 / (m + 1))
    return tuple(float(p / q * np.exp(z * se)) for z in (0, -1.96, 1.96))


def separate_counts() -> dict[str, int]:
    """Surveys passing all four tests when every cell has its own generating model, from the numbers file."""
    numbers = dict(
        line[len("\\newcommand{\\") : -1].split("}{", 1) for line in (OUT / "numbers.tex").read_text().splitlines() if line.startswith("\\newcommand")
    )
    names = {
        "four_groups": "PassFourGroups",
        "six_groups": "PassSixGroups",
        "eight_groups": "PassEightGroups",
        "linked_groups": "PassLinkedGroups",
        "three_scales": "PassThreeScales",
        "four_scales": "PassSmoothBell",
        "hybrid": "PassTwoBells",
    }
    return {key: int(numbers[name]) for key, name in names.items()}


def load() -> dict:
    tests = pd.read_csv(TABLES / "planned_tests.csv")
    real = tests[(tests.data == "real") & (tests.why == "eight")].set_index("test").ari
    simulated = tests[tests.data != "real"]
    eight = simulated[simulated.why == "eight"].pivot_table(index=["design", "data", "replicate"], columns="test", values="ari")[["Years", "2025"]]
    chosen = simulated[(simulated.why == "chosen by BIC") & (simulated.design == "partly")]
    chosen = chosen.pivot_table(index=["data", "replicate"], columns="test", values="ari")[TESTS]
    summary = pd.DataFrame({"passed": (eight >= PASS).all(axis=1), "low": (eight.Years <= real["Years"]) & (eight["2025"] <= real["2025"])})
    by = summary.groupby(level=["design", "data"])
    designs = pd.read_csv(TABLES / "planned_designs.csv").pivot_table(index=["design", "data", "replicate"], columns="test", values="ari")
    k = pd.read_csv(TABLES / "planned_k.csv").query("data != 'real'")
    outcome = k.set_index(["data", "replicate"]).k.eq(8).to_frame("eight").join((chosen >= PASS).all(axis=1).rename("passed"))
    eight_and_fail = outcome[outcome.eight & ~outcome.passed.astype(bool)].groupby("data").size()
    return {
        "real": real,
        "eight": eight,
        "eight_counts": by.sum().assign(n=by.size()),
        "bic_pass": (chosen >= PASS).all(axis=1).groupby(level="data").agg(["sum", "size"]),
        "k": k,
        "eight_and_fail": eight_and_fail,
        "four": (designs >= PASS).all(axis=1).groupby(level=["design", "data"]).sum(),
        "separate": separate_counts(),
    }


def whole_results(d: dict) -> pd.Series:
    """Surveys with both parts of the real result: BIC chooses eight, and both year scores are as low as the real ones."""
    picked = d["k"].set_index(["data", "replicate"]).k.eq(8).rename("eight")
    e = d["eight"].loc["partly"].join(picked, how="inner")
    return e[e.eight & (e["Years"] <= d["real"]["Years"]) & (e["2025"] <= d["real"]["2025"])].groupby(level="data").size()


def table_planned(d: dict) -> str:
    whole = whole_results(d)
    body = []
    for key, name in MODELS.items():
        n_k = d["bic_pass"].loc[key, "size"]
        ks = d["k"][d["k"].data == key].k.value_counts().sort_index()
        e = d["eight_counts"].loc[("partly", key)]
        body.append(
            f"{name} & {d['four'][('partly', key)]} & {d['four'][('shared', key)]} & {d['separate'].get(key, '--')} & "
            + ", ".join(f"{k}: {n}" for k, n in ks.items())
            + f" & {d['bic_pass'].loc[key, 'sum']} of {n_k} & {d['eight_and_fail'].get(key, 0)} of {n_k}"
            f" & {int(e.passed)} of {int(e.n)} & {int(e.low)} of {int(e.n)} & {whole.get(key, 0)} of {n_k} \\\\"
        )
        if key in ("linked_groups", "three_scales_linked"):
            body.append("\\addlinespace")
    body += ["\\addlinespace", "Real children & \\multicolumn{3}{c}{pass} & 8 & fail & yes & fail & & \\\\"]
    head = [
        " & \\multicolumn{3}{c}{Four groups: pass all tests, of 100} & \\multicolumn{3}{c}{BIC chooses $K$, then four tests}"
        " & \\multicolumn{2}{c}{Eight groups: two year tests} & Both \\\\",
        "\\cmidrule(lr){2-4}\\cmidrule(lr){5-7}\\cmidrule(lr){8-9}",
        "Generating model & Partly shared & Shared & Separate & $K$ chosen: surveys & Pass all & $K=8$, fail & Pass both & As low as real & (of 50) \\\\",
    ]
    return simple_table("lccccccccc", head, body)


def table_stability() -> str:
    s = pd.read_csv(TABLES / "linked_stability.csv")
    names = {"linked_groups": "Four classes, diagnoses linked", "three_scales": "Three scales"}
    columns = ["smallest_jaccard", *(f"{t}: ari" for t in TESTS)]
    body = []
    for key, name in names.items():
        g = s[s.data == key]
        body.append(f"{name} ({len(g)} surveys) & " + " & ".join(f"{g[c].median():.2f} ({g[c].min():.2f} to {g[c].max():.2f})" for c in columns) + " \\\\")
    r = s[s.data == "real"].iloc[0]
    body += ["\\addlinespace", "Real children & " + " & ".join(f"{r[c]:.2f}" for c in columns) + " \\\\"]
    head = [
        " & Least stable class & \\multicolumn{4}{c}{Replication of four linked classes (ARI)} \\\\",
        "\\cmidrule(lr){3-6}",
        "Children & (mean Jaccard) & Years & 2025 & Ages 6--11 & Ages 12--17 \\\\",
    ]
    return simple_table("lccccc", head, body)


CV_NAMES = {
    "four_groups": "Four classes",
    "six_groups": "Six classes",
    "eight_groups": "Eight classes",
    "linked_groups": "Four classes, eight diagnoses linked",
    "three_scales": "Three scales",
    "four_scales": "Four scales",
    "three_scales_linked": "Three scales, eight diagnoses linked",
    "four_scales_linked": "Four scales, eight diagnoses linked",
}


def cv_totals() -> pd.DataFrame:
    """Held-out log-likelihood by model (rows) and way of sharing (columns), the best pull for the partly shared."""
    cv = pd.read_csv(TABLES / "cells_cv.csv")
    totals = cv.groupby(["model", "sharing", "pull"], dropna=False).heldout.sum()
    return totals.groupby(level=["model", "sharing"]).max().unstack()


def supp_cv() -> str:
    t = cv_totals()
    body = []
    for key, name in CV_NAMES.items():
        r = t.loc[key]
        body.append(
            f"{name} & $-${abs(r['shared']):,.0f} & " + " & ".join(whole(r[c] - r["shared"]) for c in ("shared items", "partly shared", "separate")) + " \\\\"
        )
    head = [
        " & Shared: & \\multicolumn{3}{c}{Gain over shared} \\\\",
        "\\cmidrule(lr){3-5}",
        "Model & held-out log-likelihood & Shared items & Partly shared & Separate \\\\",
    ]
    return simple_table("lrrrr", head, body)


def supp_designs(d: dict) -> str:
    body = []
    for design, name in (("partly", "Partly shared"), ("shared", "Shared"), ("separate", "Separate")):
        for key in MODELS:
            if (design, key) not in d["eight_counts"].index:
                continue
            e, w = d["eight_counts"].loc[(design, key)], d["eight"].loc[(design, key)]
            cells = " & ".join(f"{w[t].median():.2f} ({w[t].min():.2f} to {w[t].max():.2f})" for t in ("Years", "2025"))
            body.append(f"{name} & {MODELS[key]} & {cells} & {int(e.passed)} of {int(e.n)} & {int(e.low)} of {int(e.n)} \\\\")
        body.append("\\addlinespace")
    body.append(f" & Real children & {d['real']['Years']:.2f} & {d['real']['2025']:.2f} & fail & \\\\")
    return simple_table("llcccc", ["Design & Generating model & Years (ARI) & 2025 (ARI) & Pass both & As low as real \\\\"], body)


def supp_age() -> str:
    a = pd.read_csv(TABLES / "age_by_group.csv")
    body = [
        f"{r['group']} & {int(r['n']):,d} & {r['mean']:.1f} ({r['sd']:.1f}) & "
        + " & ".join(f"{r[c]:.0f}\\%" for c in ("6-8", "9-11", "12-14", "15-17"))
        + " \\\\"
        for _, r in a.iterrows()
    ]
    return simple_table("lrrrrrr", ["Group & Children & Mean age (SD) & 6--8 & 9--11 & 12--14 & 15--17 \\\\"], body)


def supp_without() -> str:
    p = pd.read_csv(TABLES / "without_autism_profiles.csv")
    flags = [c for c in p.columns if c not in ("side", "share")]
    pretty = {
        "adhd": "ADHD",
        "dev_delay": "Developmental delay",
        "speech": "Speech or language disorder",
        "learning": "Learning disability",
        "intellectual": "Intellectual disability",
        "behavior": "Behavior or conduct problems",
        "headache": "Frequent headaches",
        "heart": "Heart condition",
        "blood": "Blood disorder",
        "deafness": "Hearing problems",
        "blindness": "Vision problems",
        "tourette": "Tourette syndrome",
        "down_syndrome": "Down syndrome",
        "cerebral_palsy": "Cerebral palsy",
    }
    body = ["Share of children & " + " & ".join(f"{v:.2f}" for v in p.share) + " \\\\", "\\addlinespace"]
    body += [f"{pretty.get(f, f.replace('_', ' ').capitalize())} & " + " & ".join(f"{v:.2f}" for v in p[f]) + " \\\\" for f in flags]
    head = [
        " & \\multicolumn{4}{c}{With autism} & \\multicolumn{4}{c}{Without autism} \\\\",
        "\\cmidrule(lr){2-5}\\cmidrule(lr){6-9}",
        " & " + " & ".join(f"Group {k}" for k in [1, 2, 3, 4] * 2) + " \\\\",
    ]
    return simple_table("lcccccccc", head, body)


def supp_fidelity() -> str:
    f = pd.read_csv(TABLES / "planned_fidelity.csv")
    real = f[f.data == "real"].iloc[0]
    rows = (
        ("mean", "Diagnoses per child, mean", "{:.2f}"),
        ("none", "Share with none of the 18 (\\%)", "{:.1f}"),
        ("patterns", "Distinct answer patterns", "{:,.0f}"),
        ("adhd_anxiety", "Children with exactly ADHD and anxiety", "{:.0f}"),
        ("pair_gap", "Mean gap in pair rates from the real survey", "{:.4f}"),
    )
    body = []
    for column, name, form in rows:
        cells = [form.format(real[column]) if column != "pair_gap" else ""]
        for key in [m for m in MODELS if m in set(f.data)]:
            g = f[f.data == key][column]
            cells.append(f"{form.format(g.min())}--{form.format(g.max())}")
        body.append(f"{name} & " + " & ".join(cells) + " \\\\")
    head = [
        " & & \\multicolumn{4}{c}{Groups} & \\multicolumn{2}{c}{Scales} \\\\",
        "\\cmidrule(lr){3-6}\\cmidrule(lr){7-8}",
        "Fact & Real & Four & Six & Eight & Four, linked & Three & Four \\\\",
    ]
    return simple_table("lccccccc", head, body)


def supp_equal() -> str:
    """Held-out leads of the linked scales over the linked groups, and BIC, all fitted with the same settings."""
    fits = pd.read_csv(TABLES / "linked_scales_fits.csv").set_index("model")
    held = pd.read_csv(TABLES / "linked_scales_heldout.csv").set_index(["split", "model"])
    names = {
        "linked four groups": "Four classes, eight diagnoses linked",
        "3 scales": "Three scales",
        "4 scales": "Four scales",
        "3 scales, linked": "Three scales, eight diagnoses linked",
        "4 scales, linked": "Four scales, eight diagnoses linked",
        "8 groups": "Eight classes",
    }
    body = []
    for key, name in names.items():
        lead = [
            "" if key == "linked four groups" else f"{whole(-held.loc[(s, key), 'linked_minus_model'])} ({held.loc[(s, key), 'se']:.0f})"
            for s in ("2022_24", "2025")
        ]
        body.append(f"{name} & {int(fits.loc[key, 'parameters'])} & {fits.loc[key, 'bic']:,.0f} & " + " & ".join(lead) + " \\\\")
    head = [" & & & \\multicolumn{2}{c}{Lead over linked classes (SE)} \\\\", "\\cmidrule(lr){4-5}", "Model & Parameters & BIC & 2022 to 2024 & 2025 \\\\"]
    return simple_table("lrrrr", head, body)


def macros(d: dict) -> list[str]:
    v: dict[str, object] = {"RealYearsEight": f"{d['real']['Years']:.2f}", "RealNewEight": f"{d['real']['2025']:.2f}"}
    for key, tag in TAG.items():
        v[f"Partly{tag}"], v[f"Once{tag}"], v[f"Apart{tag}"] = d["four"][("partly", key)], d["four"][("shared", key)], d["separate"].get(key, "--")
        v[f"ChoseEight{tag}"], v[f"EightFail{tag}"] = int((d["k"][d["k"].data == key].k == 8).sum()), d["eight_and_fail"].get(key, 0)
        v[f"BicPass{tag}"], v[f"BicN{tag}"] = d["bic_pass"].loc[key, "sum"], d["bic_pass"].loc[key, "size"]
        e = d["eight_counts"].loc[("partly", key)]
        v[f"EightPass{tag}"], v[f"EightLow{tag}"], v[f"EightN{tag}"] = int(e.passed), int(e.low), int(e.n)
    for design, tag in (("shared", "Once"), ("separate", "Apart")):
        for key in ("eight_groups", "three_scales"):
            e = d["eight_counts"].loc[(design, key)]
            v[f"EightPass{tag}{TAG[key]}"], v[f"EightLow{tag}{TAG[key]}"] = int(e.passed), int(e.low)
    # Both parts of the real result: BIC chooses eight, and both year scores are as low as the real ones.
    whole_result = whole_results(d)
    v["WholeHybrid"], v["WholeLinkedS"] = whole_result.get("hybrid", 0), whole_result.get("three_scales_linked", 0)
    v["WholeOthers"] = whole_result.drop(["hybrid", "three_scales_linked"], errors="ignore").sum()
    a, b = d["eight_counts"].loc[("partly", "three_scales")], d["eight_counts"].loc[("partly", "eight_groups")]
    for design, tag in (("shared", "Once"), ("separate", "Apart")):
        x, y = d["eight_counts"].loc[(design, "three_scales")], d["eight_counts"].loc[(design, "eight_groups")]
        r = ratio(x.low, x.n, y.low, y.n)
        v[f"LowRatio{tag}"], v[f"LowRatio{tag}Low"], v[f"LowRatio{tag}High"] = f"{r[0]:.0f}", f"{r[1]:.1f}", f"{r[2]:.0f}"
    for tag, r in (("LowRatio", ratio(a.low, a.n, b.low, b.n)), ("PassRatio", ratio(b.passed, b.n, a.passed, a.n))):
        v[tag], v[f"{tag}Low"], v[f"{tag}High"] = f"{r[0]:.0f}", f"{r[1]:.1f}" if r[1] < 10 else f"{r[1]:.0f}", f"{r[2]:.0f}"
    groups, scales = ["four_groups", "six_groups", "eight_groups"], ["three_scales", "four_scales"]
    v["BicPassGroups"], v["BicNGroups"] = (d["bic_pass"].loc[groups, c].sum() for c in ("sum", "size"))
    v["BicPassScales"], v["BicNScales"] = (d["bic_pass"].loc[scales, c].sum() for c in ("sum", "size"))
    highest = max(
        ratio(d[w][k] if w == "separate" else d["four"][(w, k)], 100, d[w][s] if w == "separate" else d["four"][(w, s)], 100)
        for w in ("partly", "shared", "separate")
        for k in ["four_groups"]
        for s in scales
    )
    v["FourRatioHigh"], v["FourRatioHighUp"] = f"{highest[0]:.1f}", f"{highest[2]:.1f}"
    t = cv_totals()
    gain = t["partly shared"] - t["shared"]
    v["CvGainLow"], v["CvGainHigh"] = f"{gain.min():.0f}", f"{gain.max():.0f}"
    for key, tag in (("eight_groups", "Eight"), ("three_scales", "ThreeS")):
        v[f"CvPartly{tag}"], v[f"CvApart{tag}"] = f"{gain[key]:.0f}", f"{t.loc[key, 'separate'] - t.loc[key, 'shared']:.0f}"
    s = pd.read_csv(TABLES / "linked_stability.csv")
    for key, tag in (("real", "Real"), ("linked_groups", "Own"), ("three_scales", "Scales")):
        g = s[s.data == key].smallest_jaccard
        v[f"Jac{tag}Low"], v[f"Jac{tag}High"] = f"{g.min():.2f}", f"{g.max():.2f}"
    starts = pd.read_csv(TABLES / "linked_starts.csv").sort_values("log_likelihood", ascending=False)
    gap = starts.log_likelihood.max() - starts.log_likelihood
    v["StartsAtBest"] = int((gap < 0.1).sum())
    second = starts[(gap >= 0.1) & (gap < 5)]
    v["StartsSecondBic"], v["StartsSecondAri"] = f"{2 * gap[second.index].min():.0f}", f"{second.ari_with_best.iloc[0]:.2f}"
    held = pd.read_csv(TABLES / "linked_scales_heldout.csv").set_index(["split", "model"])
    fits = pd.read_csv(TABLES / "linked_scales_fits.csv").set_index("model")
    v["LinkedScalesBic"] = f"{fits.loc['3 scales, linked', 'bic']:,.0f}"
    v["LinkedScalesLead"] = f"{fits.loc['linked four groups', 'bic'] - fits.loc['3 scales, linked', 'bic']:.0f}"
    for split, tag in (("2022_24", "Late"), ("2025", "New")):
        for model, name in (("3 scales, linked", "Three"), ("4 scales, linked", "Four")):
            v[f"LinkedScales{name}{tag}"], v[f"LinkedScales{name}{tag}SE"] = (
                f"{-held.loc[(split, model), 'linked_minus_model']:.0f}",
                f"{held.loc[(split, model), 'se']:.0f}",
            )
    w = pd.read_csv(TABLES / "without_autism.csv")
    r = w[w.comparison.str.startswith("with against")].iloc[0]
    both_ways = ["first sorts second", "second sorts first"]
    other = w[w.comparison == "halves of the children without autism"][both_ways].to_numpy()
    v["OtherHalvesLow"], v["OtherHalvesHigh"] = f"{other.min():.2f}", f"{other.max():.2f}"
    paper = w[w.comparison.str.startswith("the paper's")].set_index("comparison")["first sorts second"]
    for side, tag in (("with", "PaperWith"), ("without", "PaperWithout")):
        v[tag] = f"{paper[f'the paper{chr(39)}s groups against the {side}-autism fit']:.2f}"
    h = w[w.comparison == "halves of the children with autism"][both_ways].to_numpy()
    v["WithoutPairs"] = f"{int(r.n_each):,d}"
    v["WithoutA"], v["WithoutB"] = f"{r['first sorts second']:.2f}", f"{r['second sorts first']:.2f}"
    v["HalvesLow"], v["HalvesHigh"], v["HalvesMean"] = f"{h.min():.2f}", f"{h.max():.2f}", f"{h.mean():.2f}"
    age = pd.read_csv(TABLES / "age_by_group.csv").set_index("group")
    v["AgeMental"], v["AgeDevelopmental"] = f"{age.loc['Mental health and behavior', 'mean']:.1f}", f"{age.loc['Developmental and language', 'mean']:.1f}"
    return [f"\\newcommand{{\\{k}}}{{{x}}}" for k, x in v.items()]


def figure(d: dict) -> None:
    """The two year tests at eight groups, one mark per survey, and the real children."""
    plt.rcParams.update(
        {
            "font.size": 9,
            "axes.labelsize": 9,
            "legend.fontsize": 8,
            "xtick.labelsize": 8,
            "ytick.labelsize": 8,
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )
    fig, ax = plt.subplots(figsize=(4.6, 4.3), layout="constrained")
    for key, name, marker, fill, ink in (
        ("eight_groups", "Surveys simulated from eight classes", "s", False, "#1e3a8a"),
        ("three_scales", "Surveys simulated from three scales", "o", True, "#2f855a"),
    ):
        w = d["eight"].loc[("partly", key)]
        ax.scatter(
            w["Years"], w["2025"], s=16, marker=marker, facecolor=ink if fill else "none", edgecolor=ink, linewidth=0.8, alpha=0.75, label=f"{name} ({len(w)})"
        )
    ax.scatter(d["real"]["Years"], d["real"]["2025"], s=190, marker="*", color="black", edgecolor="white", linewidth=0.8, zorder=5, label="Real children")
    for line in (ax.axvline, ax.axhline):
        line(PASS, color="#6b6b6b", linestyle=":", linewidth=1, zorder=0)
    ax.set(
        xlabel="Agreement across years: 2016–2021 against 2022–2024 (ARI)",
        ylabel="Agreement with a fresh fit to 2025 (ARI)",
        xlim=(0.3, 0.95),
        ylim=(0.3, 0.95),
    )
    ax.set_aspect("equal")
    ax.text(0.655, 0.305, "pass mark, 0.65", ha="left", va="bottom", color="#5a5a5a", fontsize=8)
    fig.legend(loc="outside lower center", ncols=1, frameon=False)
    fig.savefig(FIGURES / "planned_tests.png", dpi=400)
    plt.close(fig)
    outside = [
        (k, int(((d["eight"].loc[("partly", k)] < 0.3) | (d["eight"].loc[("partly", k)] > 0.95)).any(axis=1).sum())) for k in ("eight_groups", "three_scales")
    ]
    log(f"   surveys outside the axes: {outside}")


def main() -> None:
    d = load()
    files = {
        "table_planned": table_planned(d),
        "table_stability": table_stability(),
        "supp_cv": supp_cv(),
        "supp_designs": supp_designs(d),
        "supp_age": supp_age(),
        "supp_without": supp_without(),
        "supp_fidelity": supp_fidelity(),
        "supp_equal": supp_equal(),
        "planned_numbers": "% Generated by scripts/make_planned_tables.py. Do not edit by hand.\n" + "\n".join(macros(d)),
    }
    for name, text in files.items():
        (OUT / f"{name}.tex").write_text(text + "\n")
    figure(d)
    log(f"wrote {len(files)} files to {OUT}")


if __name__ == "__main__":
    main()
