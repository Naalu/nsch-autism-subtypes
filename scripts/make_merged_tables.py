"""Tables and numbers for the simulations with merged diagnoses (step 49) and the children with ADHD (step 50)."""

from __future__ import annotations

import pandas as pd

from _common import log
from make_paper_tables import OUT, TABLES, simple_table

PASS = 0.65
TESTS = ["Years", "2025", "Ages 6 to 11", "Ages 12 to 17"]
WITHOUT = {
    "three_scales": "Three dimensions",
    "four_scales": "Four dimensions",
    "three_scales_linked": "Three dimensions, extra pairs",
    "free_scales": "Three dimensions, uneven spread",
    "free_scales4": "Four dimensions, uneven spread",
}
WITH = {
    "four_groups": "Four simple subtypes",
    "six_groups": "Six simple subtypes",
    "linked_groups": "Four subtypes, linked diagnoses",
    "linked_second": "The same, second solution",
}
BOTH = {"hybrid": "Subtypes plus dimensions"}


def passed(table: pd.DataFrame, analysis: str = "") -> pd.Series:
    """Whether all four scores of an analysis reach the threshold."""
    return (table[[f"{analysis} {t}".strip() for t in TESTS]] >= PASS).all(axis=1)


def counts(full: pd.DataFrame) -> dict[str, int]:
    rule = passed(full, "rule")
    return {
        "n": len(full),
        "any": int(rule.sum()),
        "two": int((rule & (full.rule_k == 2)).sum()),
        "course": int((rule & ~passed(full, "bic")).sum()),
        "planned": int(passed(full, "bic").sum()),
    }


def scores(row: pd.Series, analysis: str = "") -> str:
    return " & ".join(f"{row[f'{analysis} {t}'.strip()]:.2f}" for t in TESTS)


def main() -> None:
    four, full = (pd.read_csv(TABLES / f"merged_start_{stem}.csv") for stem in ("four", "all"))
    real = full[full.data == "real"].iloc[0]
    v, body, made = {}, [], {}
    for kind, names in (("With subtypes", WITH), ("Without subtypes", WITHOUT), ("Both", BOTH)):
        body += ["\\addlinespace"] * bool(body) + [f"\\emph{{{kind}}} & & & & \\\\"]
        for key, name in names.items():
            of_four, c = four[four.data == key], counts(full[full.data == key])
            if len(of_four) != 100 or c["n"] < 25:
                raise ValueError(f"step 49 is incomplete for {key}")
            made[key] = {"four": int(passed(of_four).sum()), **{k: round(100 * c[k] / c["n"]) for k in ("any", "two", "course", "planned")}}
            body.append(f"\\quad {name} & {made[key]['four']} & " + " & ".join(f"{c[k]} of {c['n']}" for k in ("planned", "any", "two")) + " \\\\")
    k = int(real.rule_k)
    body += ["\\addlinespace", f"Real children & fail & fail ({int(real.bic_k)} groups) & pass ({k} groups) & {'yes' if k == 2 else 'no'} \\\\"]
    head = [" & Always & Planned & Second rule, & Two groups by \\\\", "Generating model & four groups & analysis & any number & the second rule \\\\"]
    files = {"supp_merged_start": simple_table("lcccc", head, body)}
    for tag, names in (("None", WITHOUT), ("With", WITH), ("Linked", {m: WITH[m] for m in ("linked_groups", "linked_second")})):
        for what, short in (("four", "Four"), ("any", "Any"), ("two", "Two"), ("course", "Course"), ("planned", "Planned")):
            values = [made[m][what] for m in names]
            v |= {f"Start{short}{tag}Low": min(values), f"Start{short}{tag}High": max(values)}
    v |= {"StartFourSimple": made["four_groups"]["four"], "StartFourSix": made["six_groups"]["four"], "StartFourBoth": made["hybrid"]["four"]}
    v |= {"StartAnyBoth": made["hybrid"]["any"], "StartSurveys": 25}
    v |= {"StartRealTwoLow": f"{min(real[f'rule {t}'] for t in TESTS):.2f}", "StartRealTwoHigh": f"{max(real[f'rule {t}'] for t in TESTS):.2f}"}
    v |= {"StartRealSixNew": f"{real['bic 2025']:.2f}", "StartRealBic": int(real.bic_k)}

    variants = {"": "All 27,340 children, 17 diagnoses", "_third": "8,891 of them at random", "_merged": "All, four diagnoses merged"}
    rows, sample = [], pd.read_csv(TABLES / "adhd_sample.csv")
    old = sample[sample.year < 2025]
    v |= {"AdhdChildren": f"{old['all answered'].sum():,}", "AdhdNew": f"{sample[sample.year == 2025]['all answered'].sum():,}"}
    if v["AdhdChildren"] != "27,340":
        raise ValueError("the caption gives another number of children")
    for tag, name in variants.items():
        own, made_four = pd.read_csv(TABLES / f"adhd_real{tag}.csv").iloc[0], pd.read_csv(TABLES / f"adhd_four{tag}.csv")
        n = {m: int(passed(made_four[made_four.data == m]).sum()) for m in ("three_scales", "four_scales", "four_groups")}
        rows.append(f"{name} & {scores(own, 'four')} & " + " & ".join(map(str, n.values())) + " \\\\")
        short = {"": "All", "_third": "Third", "_merged": "Merged"}[tag]
        v |= {f"Adhd{short}Three": n["three_scales"], f"Adhd{short}Four": n["four_scales"], f"Adhd{short}Simple": n["four_groups"]}
        v |= {f"Adhd{short}Low": f"{min(own[f'four {t}'] for t in TESTS):.2f}", f"Adhd{short}High": f"{max(own[f'four {t}'] for t in TESTS):.2f}"}
    head = [
        " & \\multicolumn{4}{c}{Agreement score, real children} & \\multicolumn{3}{c}{Surveys passing, of 100} \\\\",
        "\\cmidrule(lr){2-5}\\cmidrule(lr){6-8}",
        " & & & & & \\multicolumn{2}{c}{Without subtypes} & With \\\\",
        "\\cmidrule(lr){6-7}",
        "Children & Years & 2025 & 6--11 & 12--17 & 3 dimensions & 4 dimensions & 4 simple \\\\",
    ]
    files["supp_adhd"] = simple_table("lccccccc", head, rows)
    thirds = pd.read_csv(TABLES / "adhd_all.csv")
    for m, short in (("three_scales", "Three"), ("four_scales", "Four"), ("four_groups", "Simple")):
        c = counts(thirds[thirds.data == m])
        v |= {f"AdhdPlanned{short}": c["planned"], f"AdhdAny{short}": c["any"], "AdhdFullN": c["n"]}
    profile = pd.read_csv(TABLES / "adhd_profiles.csv")
    v |= {f"AdhdShare{w}": f"{100 * s:.0f}" for w, s in zip(("One", "Two", "Three", "Last"), profile.share, strict=True)}
    lines = [f"\\newcommand{{\\{k}}}{{{x}}}" for k, x in v.items()]
    files["merged_numbers"] = "\n".join(["% Generated by scripts/make_merged_tables.py. Do not edit by hand.", *lines])
    for name, text in files.items():
        (OUT / f"{name}.tex").write_text(text.replace("make_paper_tables", "make_merged_tables") + "\n")
    log("\n".join(lines))


if __name__ == "__main__":
    main()
