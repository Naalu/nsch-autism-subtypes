"""Tables, numbers and the figure for the planned procedure and the comparisons on equal terms (steps 40 to 42).

Reads reports/tables and writes paper/generated/ and
reports/figures/results/planned_tests.png. It does no analysis beyond counts,
ranges and the interval of a ratio of two counts.

Usage::

    python scripts/make_planned_tables.py
"""

from __future__ import annotations

import json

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
    "hybrid": "Hybrid (scales, second cluster)",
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


def numbers_file() -> dict[str, str]:
    lines = (OUT / "numbers.tex").read_text().splitlines()
    return dict(line[len("\\newcommand{\\") : -1].split("}{", 1) for line in lines if line.startswith("\\newcommand"))


def separate_counts() -> dict[str, int]:
    """Surveys passing all four tests when every cell has its own generating model, from the numbers file."""
    numbers = numbers_file()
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
    bunching = pd.read_csv(TABLES / "planned_bunching.csv").set_index(["data", "replicate"]).score
    picked = k[k.data != "real"].set_index(["design", "data", "replicate"]).k.eq(8).rename("chose_eight")
    whole_result = summary.join(picked, how="inner")
    whole_result = (whole_result.low & whole_result.chose_eight).groupby(level=["design", "data"]).agg(["sum", "size"])
    return {
        "lowest": designs[TESTS].min(axis=1),
        "k_all": k[k.data != "real"],
        "bunching": bunching.drop("real"),
        "bunching_real": float(bunching.loc["real"].iloc[0]),
        "whole": whole_result,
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


def supp_paths(d: dict) -> str:
    """Four groups held fixed, and the path that led to four, under the three ways of fitting the generating models."""
    numbers = numbers_file()
    old = {
        "four_groups": ("ChoseFourPassFourGroups", 100),
        "six_groups": ("RevBothSixGroups", int(numbers["RevNSixGroups"])),
        "eight_groups": ("RevBothEightGroups", int(numbers["RevNEightGroups"])),
        "linked_groups": ("RevBothLinked", int(numbers["RevNLinked"])),
        "three_scales": ("ChoseFourPassThreeScales", 100),
        "four_scales": ("ChoseFourPassSmoothBell", 100),
        "hybrid": ("ChoseFourPassTwoBells", 100),
    }
    body = [
        f"{name} & {d['four'][('partly', key)]} & {d['four'][('shared', key)]} & {d['separate'].get(key, '--')} & {count(d['rule'][key], d['rule_n'][key])}"
        f" & {count(numbers[old[key][0]], old[key][1]) if key in old else '--'} \\\\"
        for key, name in MODELS.items()
    ]
    head = [
        " & \\multicolumn{3}{c}{Four groups held fixed, of 100} & \\multicolumn{2}{c}{Rule chooses four, four pass} \\\\",
        "\\cmidrule(lr){2-4}\\cmidrule(lr){5-6}",
        "Generating model & Partly shared & Shared & Separate & Partly shared & Separate \\\\",
    ]
    return simple_table("lccccc", head, body)


TYPICAL = 0.05  # a feature is reproduced when the real value is not in either 5% tail of a model's surveys
MARKS = (0.60, 0.65, 0.70, 0.75, 0.80)


def supp_marks(d: dict) -> str:
    """Four groups held fixed: surveys passing all four tests at other pass marks, partly shared and shared models."""
    lowest = d["lowest"]
    body = [
        f"{name} & " + " & ".join(str(int((lowest.loc[(design, key)] >= m).sum())) for design in ("partly", "shared") for m in MARKS) + " \\\\"
        for key, name in MODELS.items()
    ]
    real = " & ".join("pass" if 0.7095 > m else "fail" for m in MARKS)
    body += ["\\addlinespace", f"Real children & {real} & {real} \\\\"]
    head = [
        " & \\multicolumn{5}{c}{Partly shared} & \\multicolumn{5}{c}{Shared} \\\\",
        "\\cmidrule(lr){2-6}\\cmidrule(lr){7-11}",
        "Generating model & " + " & ".join(f"{m:.2f}" for m in MARKS * 2) + " \\\\",
    ]
    return simple_table("l" + "c" * 10, head, body)


def supp_k(d: dict) -> str:
    """The number of groups BIC chose, by how the generating model was fitted."""
    body = []
    for key, name in MODELS.items():
        cells = []
        for design in DESIGNS:
            ks = d["k_all"][(d["k_all"].design == design) & (d["k_all"].data == key)].k.value_counts().sort_index()
            cells.append(", ".join(f"{k}: {n}" for k, n in ks.items()) or "--")
        body.append(f"{name} & " + " & ".join(cells) + " \\\\")
    return simple_table("lccc", ["Generating model & Partly shared & Shared & Separate \\\\"], body)


def supp_bunching(d: dict) -> str:
    b, real = d["bunching"], d["bunching_real"]
    body = []
    for key, name in MODELS.items():
        s = b.loc[key]
        body.append(f"{name} & {s.median():.0f} ({s.min():.0f} to {s.max():.0f}) & {count((s >= real).sum(), len(s))} \\\\")
    body += ["\\addlinespace", f"Real children & {real:.0f} & \\\\"]
    return simple_table("lcc", ["Generating model & Bunching score, median (range) & At or above the real children \\\\"], body)


FIT_NAMES = {
    "hybrid_4_2": ("Hybrid: four scales with a second cluster", 89),
    "hybrid_4_3": ("Hybrid: four scales with two more clusters", 94),
    "hybrid_2_2": ("Hybrid: two scales with a second cluster", 56),
    "scales_4": ("Four scales", 84),
    "scales_3": ("Three scales", 69),
    "scales_2": ("Two scales", 53),
    "linked_3": ("Three scales, eight diagnoses linked", 97),
    "linked_4": ("Four scales, eight diagnoses linked", 112),
}


def best_fits() -> pd.DataFrame:
    """The best fit found for every model of Table 2: ten starts for scales and hybrids, twenty for classes."""
    fits = pd.read_csv(TABLES / "final_fits.csv")
    n = 8891
    rows = []
    for key, (name, k) in FIT_NAMES.items():
        f = fits[fits.model == key].sort_values("bic")
        if f.empty:
            log(f"   no fit of {key} in final_fits.csv: left out of the fit table")
            continue
        rows.append((key, name, k, len(f), f.log_likelihood.iloc[0], f.bic.iloc[0], f.bic.iloc[-1] - f.bic.iloc[0], f.largest_slope.iloc[0] > 9.99))
        assert abs(-2 * f.log_likelihood.iloc[0] + k * np.log(n) - f.bic.iloc[0]) < 0.5, key
    classes = pd.read_csv(TABLES / "model_comparison.csv").query("family == 'latent class'").set_index("size")
    for size, word in ((8, "Eight"), (7, "Seven"), (6, "Six"), (4, "Four")):
        r = classes.loc[size]
        rows.append((f"classes_{size}", f"{word} classes", int(r.n_parameters), 20, -(r.bic - r.n_parameters * np.log(n)) / 2, r.bic, np.nan, False))
    linked = pd.read_csv(TABLES / "linked_fits.csv")
    for block, what in (("B", "eight diagnoses linked"), ("A", "four diagnoses linked")):
        r = linked[linked.block == block].sort_values("bic").iloc[0]
        word = {4: "Four", 7: "Seven"}[int(r.groups)]
        rows.append((f"linked_{word}", f"{word} classes, {what}", int(r.parameters), 20, -(r.bic - r.parameters * np.log(n)) / 2, r.bic, np.nan, False))
    out = pd.DataFrame(rows, columns=["key", "name", "parameters", "starts", "log_likelihood", "bic", "spread", "at_limit"]).set_index("key")
    return out.sort_values("bic")


def table_fit_best() -> str:
    f = best_fits()
    base = round(f.loc["scales_4", "bic"])
    body = []
    for _, r in f.iterrows():
        gap = round(r.bic) - base
        cell = "0" if gap == 0 else whole(gap)
        mark = "$^{a}$" if r.at_limit else ""
        body.append(f"{r['name']}{mark} & {r.parameters} & {r.starts} & $-${abs(round(r.log_likelihood)):,d} & {round(r.bic):,d} & {cell} \\\\")
    return simple_table("lrrrrr", ["Model & Parameters & Starts & Log-likelihood & BIC & Difference \\\\"], body)


def supp_race() -> str:
    s = pd.read_csv(TABLES / "race_adjusted.csv")
    s = s[s.adjusted_for == "age_group+sex+year"]
    groups = list(dict.fromkeys(s.group))
    body = []
    for level in dict.fromkeys(s.level):
        part = s[s.level == level].set_index("group")
        cells = " & ".join(f"{100 * part.loc[g, 'share']:.0f} ({100 * max(part.loc[g, 'low'], 0):.0f} to {100 * part.loc[g, 'high']:.0f})" for g in groups)
        body.append(f"{level} & {int(part.n.iloc[0]):,d} & {cells} \\\\")
    head = ["Race and ethnicity & Children & Fewer & Developmental & Mental health & Both kinds \\\\"]
    return simple_table("lrcccc", head, body)


def supp_fits_by_group() -> str:
    f = pd.read_csv(TABLES / "fits_by_group.csv")
    body = []
    for level in dict.fromkeys(f.level):
        part = f[f.level == level].set_index("model").bic
        classes = part[part.index.str.contains("classes")]
        best = min(part["2 scales"], part["3 scales"])
        n = int(f[f.level == level].n.iloc[0])
        cells = " & ".join(whole(x - best) if round(x - best) else "0" for x in (part["4 classes"], classes.min(), part["2 scales"], part["3 scales"]))
        body.append(f"{level} & {n:,d} & {cells} & {classes.idxmin().split()[0]} \\\\")
    head = [
        " & & \\multicolumn{4}{c}{BIC minus that of the better scale model} & Classes with \\\\",
        "\\cmidrule(lr){3-6}",
        "Children & Number & Four classes & Best classes & Two scales & Three scales & the lowest BIC \\\\",
    ]
    return simple_table("lrrrrrc", head, body)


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


def table_match(d: dict) -> str:
    """Four features of the real children against surveys from each model; an asterisk marks a feature that the model reproduces."""
    real_gap = d["gaps"].loc["real", "eight"].iloc[0]
    body = []
    for key, name in MODELS.items():
        k = d["k_all"][(d["k_all"].design == "partly") & (d["k_all"].data == key)].k
        far = d["far"].loc[("partly", key)]
        above = {"bunching": (d["bunching"].loc[key] >= d["bunching_real"]), "gap": (d["gaps"].loc[key, "eight"] >= real_gap)}
        cells = [(int((k == 8).sum()), len(k), (k == 8).mean() >= TYPICAL), (int(far.far), int(far.n), far.far / far.n >= TYPICAL)]
        cells += [(int(s.sum()), len(s), TYPICAL <= s.mean() <= 1 - TYPICAL) for s in above.values()]
        body.append(f"{name} & " + " & ".join(f"{x} of {n}{'$^{*}$' if match else ''}" for x, n, match in cells) + " \\\\")
        if key in ("linked_groups", "three_scales_linked"):
            body.append("\\addlinespace")
    head = [
        " & BIC chooses & Year scores at least & Children bunched at & Eight classes behind three \\\\",
        "Generating model & eight groups & as far out as the real & least as much & scales by at least as much \\\\",
    ]
    return simple_table("lcccc", head, body)


def table_stability() -> str:
    """Stability and replication of four linked classes: simulated surveys of two kinds and the real children."""
    s = pd.read_csv(TABLES / "linked_stability.csv")
    rows = {"smallest_jaccard": "Least stable class (mean Jaccard)", **{f"{t}: ari": f"{t.replace(' to ', '--')} (ARI)" for t in TESTS}}
    kinds = {"linked_groups": "linked classes", "three_scales": "three scales"}
    sets = {key: s[s.data == key] for key in kinds}
    real = s[s.data == "real"].iloc[0]
    body = [
        f"{label} & " + " & ".join(f"{g[c].median():.2f} ({g[c].min():.2f} to {g[c].max():.2f})" for g in sets.values()) + f" & {real[c]:.2f} \\\\"
        for c, label in rows.items()
    ]
    head = ["Measure & " + " & ".join(f"{len(sets[key])} surveys from {name}" for key, name in kinds.items()) + " & Real children \\\\"]
    return simple_table("lccc", head, body)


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
            both, far = d["whole"].loc[(design, key), ["sum", "size"]], d["far"].loc[(design, key), ["far", "n"]]
            tail = [count(e.passed, e.n), count(e.low, e.n), count(*both), count(*far)]
            body.append(" & ".join([name, MODELS[key], cells, *tail]) + " \\\\")
        body.append("\\addlinespace")
    body.append(f" & Real children & {d['real']['Years']:.2f} & {d['real']['2025']:.2f} & fail & & & \\\\")
    return simple_table(
        "llcccccc", ["Design & Generating model & Years (ARI) & 2025 (ARI) & Pass both & Both as low & Eight chosen, both as low & As far out \\\\"], body
    )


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
    """Simple counts in the real children and in surveys from every generating model; a dagger marks a range that misses the real value."""
    f = pd.read_csv(TABLES / "planned_fidelity.csv")
    real = f[f.data == "real"].iloc[0]
    facts = (("mean", "{:.2f}"), ("none", "{:.1f}"), ("patterns", "{:,.0f}"), ("adhd_anxiety", "{:.0f}"), ("pair_gap", "{:.4f}"))
    body = []
    for key, name in MODELS.items():
        s = f[f.data == key]
        cells = []
        for fact, form in facts:
            low, high = s[fact].min(), s[fact].max()
            miss = fact != "pair_gap" and not low <= real[fact] <= high
            cells.append(f"{form.format(low)} to {form.format(high)}{'$^{*}$' if miss else ''}")
        body.append(f"{name} & " + " & ".join(cells) + " \\\\")
    body += ["\\addlinespace", "Real children & " + " & ".join(form.format(real[fact]) for fact, form in facts[:-1]) + " & \\\\"]
    head = [
        " & Diagnoses & None of & Distinct & Exactly ADHD & Mean gap in \\\\",
        "Generating model & per child & the 18 (\\%) & answer patterns & and anxiety & pair rates \\\\",
    ]
    return simple_table("lccccc", head, body)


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
    scales3 = ["three_scales", "four_scales", "three_scales_linked"]
    for mark, tag in ((0.70, "Hi"), (0.75, "Top")):
        passing = (d["lowest"] >= mark).groupby(level=["design", "data"]).sum()["partly"]
        v[f"Mark{tag}Four"], v[f"Mark{tag}Six"], v[f"Mark{tag}Eight"] = (passing[k] for k in ("four_groups", "six_groups", "eight_groups"))
        v[f"Mark{tag}Linked"], v[f"Mark{tag}Hybrid"] = passing["linked_groups"], passing["hybrid"]
        v[f"Mark{tag}ScaleLow"], v[f"Mark{tag}ScaleHigh"] = passing[scales3].min(), passing[scales3].max()
    refits = pd.read_csv(TABLES / "replication_refits.csv")
    for test, tag in zip(TESTS, ("Years", "New", "Young", "Old"), strict=True):
        low, high = refits[test].quantile([0.025, 0.975])
        v[f"Refit{tag}Low"], v[f"Refit{tag}High"] = f"{low:.2f}", f"{high:.2f}"
        v[f"Refit{tag}Below"] = f"{100 * (refits[test] < PASS).mean():.0f}"
    v["RefitAllPass"] = f"{100 * (refits[TESTS] >= PASS).all(axis=1).mean():.0f}"
    fit = best_fits()
    for key, tag in (
        ("hybrid_4_2", "Hybrid"),
        ("scales_4", "FourS"),
        ("scales_3", "ThreeS"),
        ("linked_3", "LinkedThreeS"),
        ("classes_8", "Eight"),
        ("classes_4", "Four"),
        ("linked_Four", "Linked"),
    ):
        v[f"Best{tag}"] = f"{round(fit.loc[key, 'bic']):,d}"
    bic = fit.bic.round().astype(int)
    v["BestGapEightThree"], v["BestGapEightFour"] = f"{bic['classes_8'] - bic['scales_3']:,d}", f"{bic['classes_8'] - bic['scales_4']:,d}"
    v["BestGapFourFour"], v["BestGapLinkedFour"] = f"{bic['classes_4'] - bic['scales_4']:,d}", f"{bic['linked_Four'] - bic['scales_4']:,d}"
    v["BestGapLinkedThree"], v["BestGapHybrid"] = f"{bic['linked_Four'] - bic['scales_3']:,d}", f"{bic['scales_4'] - bic['hybrid_4_2']:,d}"
    v["BestSpreadFourS"], v["BestSpreadHybrid"] = f"{fit.loc['scales_4', 'spread']:.0f}", f"{fit.loc['hybrid_4_2', 'spread']:.0f}"
    checks = pd.read_csv(TABLES / "checks_by_k.csv").set_index("K").loc[8]
    v["RealEightYoung"], v["RealEightOld"] = f"{checks['age 6-11 refit']:.2f}", f"{checks['age 12-17 refit']:.2f}"
    v["BunchReal"] = f"{d['bunching_real']:.0f}"
    for key, tag in TAG.items():
        s = d["bunching"].loc[key]
        v[f"Bunch{tag}"], v[f"BunchN{tag}"] = int((s >= d["bunching_real"]).sum()), len(s)
    race = pd.read_csv(TABLES / "race_adjusted.csv").set_index(["adjusted_for", "level", "group"])
    for level, tag in (("Black, non-Hispanic", "Black"), ("White, non-Hispanic", "White")):
        for group, short in (("Developmental and language", "Dev"), ("Mental health and behavior", "Men")):
            for adjusted, more in (("age_group+sex+year", ""), ("age_group+sex+year+insurance+income", "Full")):
                s = race.loc[(adjusted, level, group)]
                v[f"Race{tag}{short}{more}"] = f"{100 * s.share:.0f}"
                v[f"Race{tag}{short}{more}Low"], v[f"Race{tag}{short}{more}High"] = f"{100 * max(s.low, 0):.0f}", f"{100 * s.high:.0f}"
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


STYLE = {
    "four_groups": ("#1e3a8a", "s"),
    "six_groups": ("#1e3a8a", "s"),
    "eight_groups": ("#1e3a8a", "s"),
    "linked_groups": ("#1e3a8a", "s"),
    "three_scales": ("#2f855a", "o"),
    "four_scales": ("#2f855a", "o"),
    "three_scales_linked": ("#2f855a", "o"),
    "hybrid": ("#8a4b08", "D"),
}
DEVELOPMENTAL = ["dev_delay", "speech", "learning", "intellectual"]
MENTAL = ["adhd", "anxiety", "behavior", "depression"]


def figure(d: dict) -> None:
    """The two year tests at eight groups: a small panel per kind of survey, one mark per survey, and the real children in each."""
    kinds = ("eight_groups", "linked_groups", "three_scales", "hybrid")
    fig, axes = plt.subplots(2, 2, figsize=(5.8, 6.0), sharex=True, sharey=True, layout="constrained")
    for ax, letter, key in zip(axes.flat, "abcd", kinds, strict=True):
        ink, marker = STYLE[key]
        w = d["eight"].loc[("partly", key)]
        ax.axvspan(PASS, 1, ymin=(PASS - 0.3) / 0.7, color="#ececec", zorder=0)
        hollow = marker == "s"
        ax.scatter(w["Years"], w["2025"], s=16, marker=marker, facecolor="none" if hollow else ink, edgecolor=ink, linewidth=0.8, alpha=0.75)
        ax.scatter(d["real"]["Years"], d["real"]["2025"], s=170, marker="*", color="black", edgecolor="white", linewidth=0.8, zorder=5)
        ax.set_title(f"({letter}) {MODELS[key]}\n{len(w)} surveys", loc="left", fontsize=10)
        ax.set(xlim=(0.3, 1), ylim=(0.3, 1), xticks=[0.4, 0.6, 0.8, 1.0], yticks=[0.4, 0.6, 0.8, 1.0])
        ax.set_aspect("equal")
        ax.spines[["top", "right"]].set_visible(False)
        outside = int(((w < 0.3) | (w > 1)).any(axis=1).sum())
        if outside:
            log(f"   {key}: {outside} surveys outside the axes")
    axes[0, 0].text(0.985, 0.985, "passes both", ha="right", va="top", fontsize=9, color="#4a4a4a")
    axes[0, 0].annotate(
        "real children",
        (d["real"]["Years"], d["real"]["2025"]),
        xytext=(0.50, 0.34),
        fontsize=9,
        arrowprops={"arrowstyle": "-", "color": "black", "linewidth": 0.7},
    )
    fig.supxlabel("Agreement across years, 2016–2021 against 2022–2024 (ARI)", fontsize=10)
    fig.supylabel("Agreement with a fresh fit to 2025 (ARI)", fontsize=10)
    fig.savefig(FIGURES / "planned_tests.png", dpi=400)
    plt.close(fig)


def wilson(x: int, n: int) -> tuple[float, float]:
    p, z = x / n, 1.96
    middle, half = (p + z**2 / (2 * n)) / (1 + z**2 / n), z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / (1 + z**2 / n)
    return 100 * (middle - half), 100 * (middle + half)


def figure_procedures(d: dict) -> None:
    """How often each kind of survey passes, under three ways of arriving at the number of groups."""
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 3.7), sharey=True, layout="constrained")
    fig.get_layout_engine().set(wspace=0.08)
    panels = (
        ("(a) Four groups,\nheld fixed", {k: (d["four"][("partly", k)], 100) for k in MODELS}),
        ("(b) Stability rule\nchooses four", {k: (d["rule"][k], d["rule_n"][k]) for k in MODELS}),
        ("(c) BIC chooses\nthe number", {k: tuple(d["bic_pass"].loc[("partly", k), ["sum", "size"]]) for k in MODELS}),
    )
    for ax, (title, counts) in zip(axes, panels, strict=True):
        for row, (key, (x, n)) in enumerate(counts.items()):
            ink, marker = STYLE[key]
            low, high = wilson(int(x), int(n))
            ax.plot([low, high], [row, row], color=ink, linewidth=1.4, zorder=2)
            ax.plot(100 * x / n, row, marker=marker, color=ink, markerfacecolor="white" if marker == "s" else ink, markersize=6.5, linestyle="none", zorder=3)
        ax.set_title(title, loc="left", fontsize=10)
        ax.set(xlim=(-4, 104), xticks=[0, 50, 100])
        ax.tick_params(labelsize=9.5)
        ax.grid(axis="x", color="#e2e2e2", linewidth=0.6)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
        for edge in (3.5, 6.5):
            ax.axhline(edge, color="#8a8a8a", linewidth=0.7)
    axes[0].set_yticks(range(len(MODELS)), list(MODELS.values()))
    axes[0].invert_yaxis()
    fig.supxlabel("Simulated surveys that pass all four tests (%)", fontsize=10)
    fig.savefig(FIGURES / "procedures.png", dpi=400)
    plt.close(fig)


def figure_profiles() -> None:
    """Condition rates in the four groups: conditions down, groups across, with the diagnoses that name the groups set apart."""
    model = json.loads((REPO / "site" / "static" / "data" / "model.json").read_text())
    flags = [c["flag"] for c in model["conditions"]]
    labels = dict(zip(flags, (c["label"] for c in model["conditions"]), strict=True))
    labels |= {
        "speech": "Speech or language disorder",
        "behavior": "Behavior or conduct problems",
        "headache": "Headaches or migraine",
        "blood": "Blood disorder",
        "deafness": "Hearing problems",
        "blindness": "Vision problems",
        "adhd": "ADHD",
    }
    names = ("Fewer\nreported\ndiagnoses", "Developmental\nand language", "Mental health\nand behavior", "Both\nkinds")
    groups = [f"{name}\n({c['weighted_share']:.0%})" for name, c in zip(names, model["classes"], strict=True)]
    rest = [f for f in flags if f not in DEVELOPMENTAL + MENTAL]
    blocks = (("Developmental and\nlanguage", DEVELOPMENTAL), ("Mental health\nand behavior", MENTAL), ("Other", rest))
    order = [f for _, block in blocks for f in block]
    data = np.array([[c["rates"][flags.index(f)] for c in model["classes"]] for f in order])
    fig, ax = plt.subplots(figsize=(7.2, 6.6), layout="constrained")
    ax.imshow(data, cmap="Greys", vmin=0, vmax=1, aspect="auto")
    for i, row in enumerate(data):
        for j, x in enumerate(row):
            ax.text(j, i, f"{x:.2f}", ha="center", va="center", fontsize=10, color="white" if x > 0.55 else "black")
    ax.set_yticks(range(len(order)), [labels[f] for f in order], fontsize=10)
    ax.set_xticks(range(len(groups)), groups, fontsize=10)
    ax.xaxis.tick_top()
    ax.tick_params(length=0)
    ax.spines[:].set_visible(False)
    start = 0
    for label, block in blocks:
        ax.text(len(groups) - 0.42, start + (len(block) - 1) / 2, label, rotation=270, ha="left", va="center", fontsize=10, multialignment="center")
        start += len(block)
        if start < len(order):
            ax.axhline(start - 0.5, color="black", linewidth=1.2)
    fig.savefig(FIGURES / "profiles.png", dpi=400)
    plt.close(fig)


def main() -> None:
    d = load()
    files = {
        "table_planned": table_planned(d),
        "table_stability": table_stability(),
        "supp_cv": supp_cv(),
        "supp_designs": supp_designs(d),
        "supp_fixed": supp_fixed(d),
        "supp_paths": supp_paths(d),
        "table_match": table_match(d),
        "supp_marks": supp_marks(d),
        "supp_k": supp_k(d),
        "supp_bunching": supp_bunching(d),
        "table_fit_best": table_fit_best(),
        "supp_race": supp_race(),
        "supp_fits_by_group": supp_fits_by_group(),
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
    figure_profiles()
    log(f"wrote {len(files)} files to {OUT}")


if __name__ == "__main__":
    main()
