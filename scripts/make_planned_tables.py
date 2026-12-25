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
DESIGNS = ("partly", "shared", "separate")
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


def as_far_out(scores: np.ndarray, real: np.ndarray) -> pd.Series:
    """Surveys whose two scores lie at least as far from their model's average as the real ones (Mahalanobis distance)."""
    centered, inverse = scores - scores.mean(axis=0), np.linalg.inv(np.cov(scores.T))
    distance = np.einsum("ij,jk,ik->i", centered, inverse, centered)
    away = real - scores.mean(axis=0)
    return pd.Series({"far": int((distance >= away @ inverse @ away).sum()), "n": len(scores)})


def load() -> dict:
    tests = pd.read_csv(TABLES / "planned_tests.csv")
    real = tests[(tests.data == "real") & (tests.why == "eight")].set_index("test").ari
    simulated = tests[tests.data != "real"]
    eight = simulated[simulated.why == "eight"].pivot_table(index=["design", "data", "replicate"], columns="test", values="ari")[["Years", "2025"]]
    chosen = simulated[simulated.why == "chosen by BIC"].pivot_table(index=["design", "data", "replicate"], columns="test", values="ari")[TESTS]
    summary = pd.DataFrame({"passed": (eight >= PASS).all(axis=1), "low": (eight.Years <= real["Years"]) & (eight["2025"] <= real["2025"])})
    by = summary.groupby(level=["design", "data"])
    designs = pd.read_csv(TABLES / "planned_designs.csv").pivot_table(index=["design", "data", "replicate"], columns="test", values="ari")
    k = pd.read_csv(TABLES / "planned_k.csv")
    rule = pd.read_csv(TABLES / "planned_rule.csv").groupby("data").four.agg(["sum", "size"])
    gaps = k[k.design == "partly"].merge(pd.read_csv(TABLES / "planned_gaps.csv"), on=["data", "replicate"]).set_index(["data", "replicate"])
    gaps = pd.DataFrame({"four": gaps.bic4 - gaps.scales3, "eight": gaps.bic8 - gaps.scales3})
    return {
        "real": real,
        "eight": eight,
        "eight_counts": by.sum().assign(n=by.size()),
        "far": eight.groupby(level=["design", "data"]).apply(lambda s: as_far_out(s.to_numpy(), real[["Years", "2025"]].to_numpy())),
        "bic_pass": (chosen >= PASS).all(axis=1).groupby(level=["design", "data"]).agg(["sum", "size"]),
        "k": k[(k.data != "real") & (k.design == "partly")],
        "rule": rule["sum"],
        "rule_n": rule["size"],
        "gaps": gaps,
        "four": (designs >= PASS).all(axis=1).groupby(level=["design", "data"]).sum(),
        "separate": separate_counts(),
    }


def count(passed, n) -> str:
    return f"{int(passed)} of {int(n)}"


def table_planned(d: dict) -> str:
    """Three procedures on the same generating models, and how typical the real scores at eight groups are."""
    body = []
    for key, name in MODELS.items():
        ks = d["k"][d["k"].data == key].k.value_counts().sort_index()
        bic = [count(*d["bic_pass"].loc[(design, key), ["sum", "size"]]) if (design, key) in d["bic_pass"].index else "--" for design in DESIGNS]
        body.append(
            f"{name} & {d['four'][('partly', key)]} of 100 & {count(d['rule'][key], d['rule_n'][key])} & "
            + ", ".join(f"{k}: {n}" for k, n in ks.items())
            + " & "
            + " & ".join(bic)
            + f" & {count(*d['far'].loc[('partly', key), ['far', 'n']])} \\\\"
        )
        if key in ("linked_groups", "three_scales_linked"):
            body.append("\\addlinespace")
    body += ["\\addlinespace", "Real children & pass & four, pass & 8 & \\multicolumn{3}{c}{fail} & \\\\"]
    head = [
        " & Four groups & Stability rule, & \\multicolumn{4}{c}{BIC chooses the number, then tests} & Eight groups: \\\\",
        "\\cmidrule(lr){4-7}",
        " & held fixed: & then tests: four & Number & Partly & & & as far out as \\\\",
        "Generating model & pass & groups that pass & chosen & shared & Shared & Separate & the real scores \\\\",
    ]
    return simple_table("lccccccc", head, body)


def supp_fixed(d: dict) -> str:
    """Four groups held fixed, under the three ways of fitting the generating models."""
    body = [f"{name} & {d['four'][('partly', key)]} & {d['four'][('shared', key)]} & {d['separate'].get(key, '--')} \\\\" for key, name in MODELS.items()]
    return simple_table("lccc", ["Generating model & Partly shared & Shared & Separate \\\\"], body)


def supp_gaps(d: dict) -> str:
    """BIC gaps on partly shared surveys: classes minus three scales."""
    g = d["gaps"]
    body = [
        f"{name} & "
        + " & ".join(
            f"{whole(g.loc[key, c].min())} to {whole(g.loc[key, c].max())} ({int((g.loc[key, c] >= g.loc['real', c].iloc[0]).sum())})"
            for c in ("four", "eight")
        )
        + " \\\\"
        for key, name in MODELS.items()
        if key in g.index.get_level_values(0)
    ]
    body += ["\\addlinespace", "Real children & " + " & ".join(whole(g.loc["real", c].iloc[0]) for c in ("four", "eight")) + " \\\\"]
    return simple_table("lcc", ["Generating model & Four classes minus three scales & Eight classes minus three scales \\\\"], body)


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
            body.append(
                f"{name} & {MODELS[key]} & {cells} & {count(e.passed, e.n)} & {count(e.low, e.n)} & {count(*d['far'].loc[(design, key), ['far', 'n']])} \\\\"
            )
        body.append("\\addlinespace")
    body.append(f" & Real children & {d['real']['Years']:.2f} & {d['real']['2025']:.2f} & fail & & \\\\")
    return simple_table("llccccc", ["Design & Generating model & Years (ARI) & 2025 (ARI) & Pass both & As low as real & As far out \\\\"], body)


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
        v[f"ChoseEight{tag}"] = int((d["k"][d["k"].data == key].k == 8).sum())
        v[f"Rule{tag}"] = d["rule"][key]
        for design, where in zip(DESIGNS, ("", "Once", "Apart"), strict=True):
            if (design, key) in d["bic_pass"].index:
                v[f"BicPass{where}{tag}"], v[f"BicN{where}{tag}"] = d["bic_pass"].loc[(design, key), ["sum", "size"]]
        v[f"Far{tag}"] = f"{100 * d['far'].loc[('partly', key), 'far'] / d['far'].loc[('partly', key), 'n']:.0f}"
        e = d["eight_counts"].loc[("partly", key)]
        v[f"EightPass{tag}"], v[f"EightLow{tag}"], v[f"EightN{tag}"] = int(e.passed), int(e.low), int(e.n)
    for design, tag in (("shared", "Once"), ("separate", "Apart")):
        for key in ("eight_groups", "three_scales"):
            e = d["eight_counts"].loc[(design, key)]
            v[f"EightPass{tag}{TAG[key]}"], v[f"EightLow{tag}{TAG[key]}"] = int(e.passed), int(e.low)
    # The whole real result: BIC chooses eight, and both year scores are as low as the real ones.
    picked = d["k"].set_index(["data", "replicate"]).k.eq(8).rename("chose_eight")
    e = d["eight"].loc["partly"].join(picked, how="inner")
    matched = e[e.chose_eight & (e["Years"] <= d["real"]["Years"]) & (e["2025"] <= d["real"]["2025"])].groupby(level="data").size()
    v["WholeHybrid"], v["WholeLinkedS"] = matched.get("hybrid", 0), matched.get("three_scales_linked", 0)
    assert matched.drop(["hybrid", "three_scales_linked"], errors="ignore").sum() == 0  # the text says "none from the other six"
    a, b = d["eight_counts"].loc[("partly", "three_scales")], d["eight_counts"].loc[("partly", "eight_groups")]
    for design, tag in (("shared", "Once"), ("separate", "Apart")):
        x, y = d["eight_counts"].loc[(design, "three_scales")], d["eight_counts"].loc[(design, "eight_groups")]
        r = ratio(x.low, x.n, y.low, y.n)
        v[f"LowRatio{tag}"], v[f"LowRatio{tag}Low"], v[f"LowRatio{tag}High"] = f"{r[0]:.0f}", f"{r[1]:.1f}", f"{r[2]:.0f}"
    for tag, r in (("LowRatio", ratio(a.low, a.n, b.low, b.n)), ("PassRatio", ratio(b.passed, b.n, a.passed, a.n))):
        v[tag], v[f"{tag}Low"], v[f"{tag}High"] = f"{r[0]:.0f}", f"{r[1]:.1f}" if r[1] < 10 else f"{r[1]:.0f}", f"{r[2]:.0f}"
    groups, scales = ["four_groups", "six_groups", "eight_groups"], ["three_scales", "four_scales"]
    for design, where in zip(DESIGNS, ("", "Once", "Apart"), strict=True):
        b = d["bic_pass"].loc[design]
        v[f"BicPass{where}Groups"], v[f"BicN{where}Groups"] = b.loc[groups, "sum"].sum(), b.loc[groups, "size"].sum()
        v[f"BicPass{where}Scales"], v[f"BicN{where}Scales"] = b.loc[scales, "sum"].sum(), b.loc[scales, "size"].sum()
    second = pd.read_csv(TABLES / "planned_second.csv").query("data != 'real'")
    own = second[second.data == "four_groups"]
    v["SecondHighest"], v["SecondN"] = f"{second.hierarchical.max():.2f}", len(second)
    v["KmeansFourLow"], v["KmeansFourHigh"] = f"{own.kmeans.min():.2f}", f"{own.kmeans.max():.2f}"
    v["FailScales"] = v["BicNScales"] - v["BicPassScales"]
    v["FailLinked"], v["FailEight"] = v["BicNLinked"] - v["BicPassLinked"], v["BicNEight"] - v["BicPassEight"]
    v["FarApartEight"] = f"{100 * d['far'].loc[('separate', 'eight_groups'), 'far'] / d['far'].loc[('separate', 'eight_groups'), 'n']:.0f}"
    for key in ("linked_groups", "three_scales", "four_scales", "three_scales_linked", "hybrid"):
        v[f"GapEight{TAG[key]}Low"], v[f"GapEight{TAG[key]}High"] = (whole(x) for x in (d["gaps"].loc[key, "eight"].min(), d["gaps"].loc[key, "eight"].max()))
    for c, tag in (("four", "Four"), ("eight", "Eight")):
        v[f"GapThree{tag}Real"] = whole(d["gaps"].loc["real", c].iloc[0])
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


def wilson(x: int, n: int) -> tuple[float, float]:
    p, z = x / n, 1.96
    middle, half = (p + z**2 / (2 * n)) / (1 + z**2 / n), z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / (1 + z**2 / n)
    return 100 * (middle - half), 100 * (middle + half)


def figure_procedures(d: dict) -> None:
    """How often each kind of survey passes, under three ways of arriving at the number of groups."""
    fig, axes = plt.subplots(1, 3, figsize=(7.1, 3.1), sharey=True, layout="constrained")
    panels = (
        ("Four groups held fixed", {k: (d["four"][("partly", k)], 100) for k in MODELS}),
        ("Stability rule chooses four,\nand the four pass", {k: (d["rule"][k], d["rule_n"][k]) for k in MODELS}),
        ("BIC chooses the number,\nand the groups pass", {k: tuple(d["bic_pass"].loc[("partly", k), ["sum", "size"]]) for k in MODELS}),
    )
    for ax, (title, counts) in zip(axes, panels, strict=True):
        for row, (key, (x, n)) in enumerate(counts.items()):
            classes = "groups" in key
            ink, marker = ("#1e3a8a", "s") if classes else ("#2f855a", "o") if key != "hybrid" else ("#8a4b08", "D")
            low, high = wilson(int(x), int(n))
            ax.plot([low, high], [row, row], color=ink, linewidth=1.2, zorder=2)
            ax.plot(100 * x / n, row, marker=marker, color=ink, markerfacecolor="white" if classes else ink, markersize=6, linestyle="none", zorder=3)
        ax.set_title(title, loc="left", fontsize=9)
        ax.set(xlim=(-3, 103), xticks=[0, 25, 50, 75, 100])
        ax.grid(axis="x", color="#e2e2e2", linewidth=0.6)
        ax.set_axisbelow(True)
        ax.axhline(3.5, color="#8a8a8a", linewidth=0.7)
        ax.axhline(6.5, color="#8a8a8a", linewidth=0.7)
    axes[0].set_yticks(range(len(MODELS)), list(MODELS.values()))
    axes[0].invert_yaxis()
    fig.supxlabel("Simulated surveys that pass (%)", fontsize=9)
    fig.savefig(FIGURES / "procedures.png", dpi=400)
    plt.close(fig)


def main() -> None:
    d = load()
    files = {
        "table_planned": table_planned(d),
        "table_stability": table_stability(),
        "supp_cv": supp_cv(),
        "supp_designs": supp_designs(d),
        "supp_fixed": supp_fixed(d),
        "supp_gaps": supp_gaps(d),
        "supp_age": supp_age(),
        "supp_without": supp_without(),
        "supp_fidelity": supp_fidelity(),
        "supp_equal": supp_equal(),
        "planned_numbers": "% Generated by scripts/make_planned_tables.py. Do not edit by hand.\n" + "\n".join(macros(d)),
    }
    for name, text in files.items():
        (OUT / f"{name}.tex").write_text(text + "\n")
    figure(d)
    figure_procedures(d)
    log(f"wrote {len(files)} files to {OUT}")


if __name__ == "__main__":
    main()
