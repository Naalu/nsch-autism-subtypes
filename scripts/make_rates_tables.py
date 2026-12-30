"""The tables on how much a pass or a failure shows, and their numbers in the text (steps 45, 50, 55, 60 and the pilot of step 61).

Every number written here comes from surveys drawn before the public freeze and is replaced by the final runs of step 61.
A ratio is the pass (or failure) rate with a kind of subtype over the rate without subtypes. Of the five models without
subtypes the one that puts the ratio closest to 1 is used. Half a survey is added to every count. The words are fixed in
docs/planned-procedure-plan.md: 10 or more strong, 3 to 10 some, under 3 little, and a range where the interval crosses a mark.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from _common import log
from make_main_displays import by_survey, four_groups_elsewhere, pass_counts, real_adhd_samples
from make_paper_tables import OUT, TABLES, simple_table
from make_planned_tables import PASS, TESTS, load

NONE = ("three_scales", "four_scales", "three_scales_linked", "smooth_linked3", "smooth_linked4")
KINDS = {"four_groups": "Four simple", "eight_groups": "Eight simple", "linked_groups": "Four linked", "linked_second": "Four linked, second solution"}
TAGS = {"four_groups": "Four", "eight_groups": "Eight", "linked_groups": "Linked", "linked_second": "Second"}
MARKS = ((10, "strong"), (3, "some"), (0, "little"))


def ratio(a: tuple[int, int], b: tuple[int, int]) -> tuple[float, float, float]:
    """Rate a over rate b with a 95% interval on the log scale, half a survey added to every count."""
    (x, n), (y, m) = a, b
    p, q = (x + 0.5) / (n + 1), (y + 0.5) / (m + 1)
    half = 1.96 * np.sqrt((1 - p) / (x + 0.5) + (1 - q) / (y + 0.5))
    return p / q, p / q * np.exp(-half), p / q * np.exp(half)


def weakest(a: tuple[int, int], none: list[tuple[int, int]]) -> tuple[float, float, float]:
    return min((ratio(a, b) for b in none), key=lambda r: abs(np.log(r[0])))


def word(r: tuple[float, float, float]) -> str:
    """The word for a ratio, or the range of words that its interval spans. Ratios below 1 are read upside down."""
    value, low, high = r if r[0] >= 1 else (1 / r[0], 1 / r[2], 1 / r[1])
    names = [next(w for mark, w in MARKS if x >= mark) for x in (max(low, 0), high)]
    return names[0] if names[0] == names[1] else f"{names[0]} to {names[1]}"


def number(x: float) -> str:
    return f"{x:.0f}" if x >= 9.95 else f"{x:.1f}" if x >= 0.095 else f"{x:.2f}"


def shown(r: tuple[float, float, float]) -> str:
    return f"{number(r[0])} ({number(r[1])}--{number(r[2])})"


def failures(c: tuple[int, int]) -> tuple[int, int]:
    return c[1] - c[0], c[1]


def counts() -> dict[str, dict[str, tuple[int, int]]]:
    """Surveys that passed and surveys run. The stability rule may choose any number of groups above one."""
    c, adhd = pass_counts(load()), four_groups_elsewhere()
    found = {"planned": c["planned"], "rule": c["stability"], "always": c["always"], "adhdbic": adhd["adhdplanned"]}
    return found | ({"adhdrule": adhd["adhdrule"]} if "adhdrule" in adhd else {})


def table_rates(c: dict, names: dict[str, str]) -> tuple[str, dict]:
    macros, body = {}, []
    for a, title in names.items():
        none = [c[a][m] for m in NONE if m in c[a]]
        low, high = (f(100 * x / n for x, n in none) for f in (min, max))
        runs, tag = sorted({n for _, n in none}), {"adhdbic": "AdhdBic", "adhdrule": "AdhdRule"}.get(a, a.capitalize())
        ran = f"{runs[0]}" if len(runs) == 1 else f"{runs[0]} to {runs[-1]}"
        macros |= {f"{tag}NoneLow": f"{low:.0f}", f"{tag}NoneHigh": f"{high:.0f}"}
        body.append(
            f"\\multicolumn{{6}}{{l}}{{\\textbf{{{title}}} (without subtypes, "
            f"{low:.0f}\\% to {high:.0f}\\% passed; {len(none)} models, {ran} surveys each)}} \\\\"
        )
        for k, label in KINDS.items():
            if k not in c[a]:
                continue
            x, n = c[a][k]
            up, down = weakest((x, n), none), weakest(failures((x, n)), [failures(b) for b in none])
            macros |= {f"{tag}{TAGS[k]}": f"{100 * x / n:.0f}", f"{tag}Ratio{TAGS[k]}": number(up[0])}
            macros |= {f"{tag}Fail{TAGS[k]}": number(down[0])}
            body.append(f"\\hspace{{1em}}{label} & {100 * x / n:.0f} & {shown(up)} & {word(up)} & {shown(down)} & {word(down)} \\\\")
        if a != list(names)[-1]:
            body.append("\\addlinespace[3pt]")
    head = [
        " & Passed & \\multicolumn{2}{c}{A pass, with subtypes against without} & \\multicolumn{2}{c}{A failure, with subtypes against without} \\\\",
        "\\cmidrule(lr){3-4}\\cmidrule(lr){5-6}",
        "Kind of subtype & (\\%) & Ratio (95\\% interval) & Evidence for & Ratio (95\\% interval) & Evidence against \\\\",
    ]
    return simple_table("lccccc", head, body), macros


def table_checks(c: dict) -> tuple[str, dict]:
    """Three checks in use, always with four groups: how often the surveys do at least as well as the real children."""
    t, real = pd.read_csv(TABLES / "pilot_checks.csv"), pd.read_csv(TABLES / "real_checks.csv").iloc[0]
    t["severity"], t["separation"] = t["severity difference"] >= real["severity difference"], t["certain"] >= real["certain"]
    t["significant"] = t["severity p"] < 0.05
    rows = {
        "severity": "Groups differ in severity as much as the real ones",
        "significant": "Groups differ in severity at all ($p < 0.05$)",
        "separation": "Children are placed as clearly as the real ones$^{a}$",
        "replication": "Groups replicate in all four tests",
    }
    out = {key: {m: (int(g[key].sum()), len(g)) for m, g in t.groupby("data")} for key in list(rows)[:3]} | {"replication": c["always"]}
    macros, body = {"RealSeverity": f"{real['severity difference']:.2f}", "RealCertain": f"{100 * real['certain']:.0f}"}, []
    for key, label in rows.items():
        rates = [100 * x / n for x, n in (out[key][m] for m in NONE)]
        low, high = min(rates), max(rates)
        macros |= {f"Check{key.capitalize()}NoneLow": f"{low:.0f}", f"Check{key.capitalize()}NoneHigh": f"{high:.0f}"}
        words = [word(weakest(out[key][k], [out[key][m] for m in NONE])) for k in KINDS if out[key][k][0]]  # a check never passed is no evidence for that kind
        log(f"   {key}: " + ", ".join(f"{m} {100 * x / n:.0f}" for m, (x, n) in out[key].items()) + f"; {words}")
        spread = f"{low:.0f}" if f"{low:.0f}" == f"{high:.0f}" else f"{low:.0f} to {high:.0f}"
        cells = [spread, *(f"{100 * out[key][k][0] / out[key][k][1]:.0f}" for k in KINDS)]
        told = (
            words[0].capitalize() if len(set(words)) == 1 else "Little to " + max((w.split(" to ")[-1] for w in words), key=["little", "some", "strong"].index)
        )
        body.append(f"{label} & {told} & " + " & ".join(cells) + " \\\\")
    head = [
        " & What a pass tells & Without & \\multicolumn{4}{c}{With subtypes} \\\\",
        "\\cmidrule(lr){4-7}",
        "Check & about subtypes & subtypes & four simple & eight simple & four linked & second solution \\\\",
    ]
    return simple_table("lcccccc", head, body), macros


def table_sizes() -> dict:
    """Ratios for a pass at each sample size, always with four groups and in the planned analysis."""
    t, macros = pd.read_csv(TABLES / "sample_size.csv"), {}
    for tag, a in (("four", "Always"), ("bic", "Planned")):
        t["passed"] = (t[[f"{tag} {x}" for x in TESTS]].fillna(-1) >= PASS).all(axis=1)
        c = {k: (int(g.passed.sum()), len(g)) for k, g in t.groupby(["model", "children"])}
        for n, name in ((1000, "OneK"), (2000, "TwoK")):
            none = [c[m, n] for m in ("three_scales", "smooth_linked4")]
            for k in ("four_groups", "eight_groups", "linked_groups"):
                r = weakest(c[k, n], none)
                macros[f"{a}{name}{TAGS[k]}"], macros[f"{a}{name}{TAGS[k]}Low"], macros[f"{a}{name}{TAGS[k]}High"] = (number(x) for x in r)
                log(f"   {a} {n} {k}: {shown(r)} {word(r)}")
    return macros


def table_advice() -> tuple[str, dict]:
    a, t = pd.read_csv(TABLES / "advice_verdicts.csv"), pd.read_csv(TABLES / "advice.csv")
    fit = t[t.kind != "real"].groupby(["truth", "survey", "kind"]).bic.first().unstack()
    gap = (fit["with"] - fit["without"]).rename("gap")  # above 0: no subtypes fit better
    truths = {
        "four_groups": "Four simple subtypes",
        "linked_groups": "Four linked subtypes",
        "three_scales": "Three dimensions",
        "smooth_linked4": "Four dimensions, both additions",
        "free_linked3": "Many small clusters",
    }
    body, macros = [], {}
    for truth, label in truths.items():
        b, g = a[(a.truth == truth) & (a.analysis == "bic")], gap.loc[truth]
        cells = [f"{b.passed.sum()}", f"{100 * b['with'].median():.0f}", f"{100 * b['without'].median():.0f}"]
        cells += [f"{(b.verdict == v).sum()}" for v in ("for", "against", "undecided")]
        cells += [f"{(g < 0).sum()}", f"{(g > 0).sum()}", f"{abs(g).min():.0f} to {abs(g).max():.0f}"]
        body.append(f"{label} & " + " & ".join(cells) + " \\\\")
    clear = gap.drop("free_linked3").reset_index()
    right = (clear.gap < 0) == clear.truth.isin(["four_groups", "linked_groups"])
    without = clear[~clear.truth.isin(["four_groups", "linked_groups"])].gap
    macros |= {"FitRight": f"{right.sum()}", "FitRightOf": f"{len(right)}", "FitNoneLow": f"{without.min():.0f}", "FitNoneHigh": f"{without.max():.0f}"}
    macros |= {"VerdictsUndecided": f"{(a.verdict == 'undecided').sum()}", "VerdictsAll": f"{len(a)}"}
    head = [
        " & Surveys & \\multicolumn{2}{c}{Median \\% that passed} & \\multicolumn{3}{c}{Verdict on} & \\multicolumn{3}{c}{Model that fitted better,} \\\\",
        " & that & \\multicolumn{2}{c}{in models fitted to it} & \\multicolumn{3}{c}{subtypes$^{a}$} & \\multicolumn{3}{c}{by BIC$^{b}$} \\\\",
        "\\cmidrule(lr){3-4}\\cmidrule(lr){5-7}\\cmidrule(lr){8-10}",
        "Truth & passed & with & without & for & against & undecided & with & without & difference \\\\",
    ]
    return simple_table("lccccccccc", head, body), macros


def table_methods() -> tuple[str, dict]:
    """k-means and Ward's clustering on the surveys on file (step 57), and the best of three methods chosen afterwards."""
    t = pd.read_csv(TABLES / "other_methods.csv")
    for a in ("four", "once", "each"):
        t[a] = (t[[f"{a} {x}" for x in TESTS]].fillna(-1) >= PASS).all(axis=1)
    lca = by_survey(load()).always
    names = {
        "four_groups": "Four simple subtypes",
        "eight_groups": "Eight simple subtypes",
        "linked_groups": "Four subtypes, linked diagnoses",
        "linked_second": "Linked diagnoses, second solution",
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
    real = t[t.model == "real"].set_index("method")
    cells = [("no" if not real.loc[m, a] else "yes") for m in ("kmeans", "ward") for a in ("four", "once", "each")]
    body, found = ["Real children & yes & " + " & ".join(cells) + " & yes \\\\", "\\addlinespace"], {}
    for m, label in names.items():
        g = {k: x.set_index("survey") for k, x in t[t.model == m].groupby("method")}
        own = lca.loc[m].astype(bool).reindex(g["kmeans"].index)
        any_of = own | g["kmeans"].four | g["ward"].four
        found[m] = [int(own.sum()), *(int(g[k][a].sum()) for k in ("kmeans", "ward") for a in ("four", "once", "each")), int(any_of.sum())]
        if m in ("free_scales", "three_scales", "hybrid"):
            body.append("\\addlinespace")
        body.append(f"{label} & " + " & ".join(map(str, found[m])) + " \\\\")
    macros = {}
    for i, tag in ((1, "KmeansFour"), (2, "KmeansOnce"), (3, "KmeansEach"), (7, "BestOf")):
        none = [found[m][i] for m in NONE]
        macros |= {f"{tag}NoneLow": str(min(none)), f"{tag}NoneHigh": str(max(none))}
    macros["KmeansOnceAllLow"] = str(min(f[2] for f in found.values()))
    head = [
        " & Latent class & \\multicolumn{3}{c}{$k$-means} & \\multicolumn{3}{c}{Ward's clustering} & Best of three, \\\\",
        "\\cmidrule(lr){3-5}\\cmidrule(lr){6-8}",
        " & four & four & once & each & four & once & each & four \\\\",
    ]
    return simple_table("lcccccccc", head, body), macros


def main() -> None:
    c = counts()
    names = {"rule": "Autism, stability rule", "planned": "Autism, BIC rule", "adhdrule": "ADHD, stability rule", "adhdbic": "ADHD, BIC rule"}
    rates, macros = table_rates(c, {k: v for k, v in names.items() if k in c})
    always, more = table_rates(c, {"always": "Always four groups, autism"})
    macros |= more
    advice, more = table_advice()
    macros |= more | table_sizes()
    files = {"table_rates": rates, "supp_rates_four": always, "table_advice": advice}
    files["table_checks"], more = table_checks(c)
    macros |= more
    macros |= {f"RuleCount{t}": f"{c['rule'][m][0]}" for t, m in zip(("Three", "Four", "Pairs", "BothThree", "BothFour"), NONE, strict=True)}
    files["supp_methods"], more = table_methods()
    macros |= more
    alike = [100 * x / n for x, n in (c["planned"][m] for m in ("three_scales", "three_scales_linked", "four_scales", "smooth_linked3"))]
    macros |= {"PlannedNoneAlikeLow": f"{min(alike):.0f}", "PlannedNoneAlikeHigh": f"{max(alike):.0f}"}
    for tag, name in (("bic", "AdhdReal"), ("rule", "AdhdRealRule")):  # samples of the real children with ADHD, as large as the autism sample
        x, n = real_adhd_samples(tag)
        macros |= {f"{name}Passed": f"{x}", f"{name}Of": f"{n}", f"{name}Percent": f"{100 * x / n:.0f}"}
    files["rates_numbers"] = "\n".join(
        ["% Generated by scripts/make_rates_tables.py. Do not edit by hand.", *(f"\\newcommand{{\\Now{k}}}{{{v}}}" for k, v in macros.items())]
    )
    for name, text in files.items():
        (OUT / f"{name}.tex").write_text(text + "\n")
    log(rates + "\n" + advice + "\n" + str(macros))


if __name__ == "__main__":
    main()
