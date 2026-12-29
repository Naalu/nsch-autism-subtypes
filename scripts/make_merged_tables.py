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
}
SMOOTH = "smooth_linked3"  # step 55, children with ADHD only
MANY = {"free_scales": "Many clusters, three dimensions", "free_scales4": "Many clusters, four dimensions"}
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
    for kind, names in (("With subtypes", WITH), ("Many small clusters", MANY), ("Without subtypes", WITHOUT), ("Subtypes and dimensions", BOTH)):
        body += ["\\addlinespace"] * bool(body) + [f"\\emph{{{kind}}} & & & & \\\\"]
        for key, name in names.items():
            of_four, c = four[four.data == key], counts(full[full.data == key])
            if len(of_four) != 100 or c["n"] < 25:
                raise ValueError(f"step 49 is incomplete for {key}")
            made[key] = {"four": int(passed(of_four).sum()), **{k: round(100 * c[k] / c["n"]) for k in ("any", "two", "course", "planned")}}
            body.append(f"\\quad {name} & {made[key]['four']} & " + " & ".join(f"{c[k]} of {c['n']}" for k in ("planned", "any", "two")) + " \\\\")
    k = int(real.rule_k)
    body += ["\\addlinespace", f"Real children & fail & fail ({int(real.bic_k)} groups) & pass ({k} groups) & {'yes' if k == 2 else 'no'} \\\\"]
    head = [" & Always & Planned & Stability rule, & Two groups by \\\\", "Generating model & four groups & analysis & any number & the stability rule \\\\"]
    files = {"supp_merged_start": simple_table("lcccc", head, body)}
    for tag, names in (("None", WITHOUT), ("Many", MANY), ("With", WITH), ("Linked", {m: WITH[m] for m in ("linked_groups", "linked_second")})):
        for what, short in (("four", "Four"), ("any", "Any"), ("two", "Two"), ("course", "Course"), ("planned", "Planned")):
            values = [made[m][what] for m in names]
            v |= {f"Start{short}{tag}Low": min(values), f"Start{short}{tag}High": max(values)}
    v |= {"StartFourSimple": made["four_groups"]["four"], "StartFourSix": made["six_groups"]["four"], "StartFourBoth": made["hybrid"]["four"]}
    v |= {"StartAnyBoth": made["hybrid"]["any"], "StartSurveys": 25}
    v |= {"StartRealTwoLow": f"{min(real[f'rule {t}'] for t in TESTS):.2f}", "StartRealTwoHigh": f"{max(real[f'rule {t}'] for t in TESTS):.2f}"}
    v |= {"StartRealSixNew": f"{real['bic 2025']:.2f}", "StartRealBic": int(real.bic_k)}

    sample = pd.read_csv(TABLES / "adhd_sample.csv")
    old = sample[sample.year < 2025]
    v |= {"AdhdChildren": f"{old['all answered'].sum():,}", "AdhdNew": f"{sample[sample.year == 2025]['all answered'].sum():,}"}
    if v["AdhdChildren"] != "27,340":
        raise ValueError("the caption gives another number of children")
    WITHOUT[SMOOTH] = "Three dimensions, both additions"
    models = {**WITH, **MANY, **WITHOUT}
    added = pd.read_csv(TABLES / "adhd_smooth.csv").assign(data=SMOOTH)
    found = {}
    for tag, short in (("", "All"), ("_third", "Third"), ("_merged", "Merged")):
        own, made_four = pd.read_csv(TABLES / f"adhd_real{tag}.csv").iloc[0], pd.read_csv(TABLES / f"adhd_four{tag}.csv")
        made_four = pd.concat([made_four, added[added.variant == {"": "all", "_merged": "merged"}.get(tag, "")]])
        n = {m: int(passed(t).sum()) for m, t in made_four.groupby("data") if len(t) == 100}
        found[short] = (own, n)
        for kind, names in (("None", WITHOUT), ("Many", MANY), ("With", WITH)):
            values = [n[m] for m in names if m in n] or ["not run"]
            v |= {f"Adhd{short}{kind}Low": min(values), f"Adhd{short}{kind}High": max(values)}
        v |= {f"Adhd{short}Three": n["three_scales"], f"Adhd{short}Four": n["four_scales"], f"Adhd{short}Simple": n["four_groups"]}
        v |= {f"Adhd{short}Low": f"{min(own[f'four {t}'] for t in TESTS):.2f}", f"Adhd{short}High": f"{max(own[f'four {t}'] for t in TESTS):.2f}"}
    for kind in ("NoneLow", "NoneHigh", "ManyLow", "ManyHigh", "WithLow", "WithHigh"):
        v[f"Adhd{kind}"] = v[f"AdhdAll{kind}"]
    v |= {"AdhdBicK": {5: "five", 6: "six"}[int(found["All"][0].bic_k)], "AdhdRuleK": {4: "four", 5: "five"}[int(found["All"][0].rule_k)]}
    checks = pd.concat([pd.read_csv(TABLES / "adhd_checks.csv"), pd.read_csv(TABLES / "adhd_smooth_checks.csv").assign(data=SMOOTH)])
    rows = []
    for kind, names in (("With subtypes", WITH), ("Many small clusters", MANY), ("Without subtypes", WITHOUT)):
        rows += ["\\addlinespace"] * bool(rows) + [f"\\emph{{{kind}}} & & & & & \\\\"]
        for m in names:
            if m not in found["All"][1]:
                continue
            cells = [str(found[short][1].get(m, "--")) for short in ("All", "Third", "Merged")]
            t = checks.query("data == @m")
            cells += [f"{t[c].min():,.0f} to {t[c].max():,.0f}".replace("-", "$-$") for c in ("gap", "bunching")]
            rows.append(f"\\quad {models[m]} & " + " & ".join(cells) + " \\\\")
    rows += ["\\addlinespace", "\\emph{Real children} & & & & & \\\\"]
    for test, label in zip(TESTS, ("Score across years", "Score in 2025", "Score at ages 6 to 11", "Score at ages 12 to 17"), strict=True):
        shown = [f"{found[short][0][f'four {test}']:.2f}" for short in ("All", "Third", "Merged")]
        rows.append(f"\\quad {label} & " + " & ".join(shown) + " & & \\\\")
    real_checks = checks.query("data == 'real'").iloc[0]
    rows.append(f"\\quad BIC gap and bunching & & & & {real_checks.gap:,.0f} & {real_checks.bunching:.0f} \\\\".replace("-", "$-$"))
    head = [
        " & \\multicolumn{3}{c}{Surveys passing with four groups, of 100} & \\multicolumn{2}{c}{All children, 20 surveys} \\\\",
        "\\cmidrule(lr){2-4}\\cmidrule(lr){5-6}",
        " & All 27,340 & 8,891 of them & All, four & BIC, eight groups & \\\\",
        "Generating model & children & at random & diagnoses merged & minus three dimensions & Bunching \\\\",
    ]
    files["supp_adhd"] = simple_table("lccccc", head, rows)
    thirds = pd.read_csv(TABLES / "adhd_all.csv")
    for m, short in (("three_scales", "Three"), ("four_scales", "Four"), ("four_groups", "Simple")):
        c = counts(thirds[thirds.data == m])
        v |= {f"AdhdPlanned{short}": c["planned"], f"AdhdAny{short}": c["any"], "AdhdFullN": c["n"]}
    two = pd.read_csv(TABLES / "merged_two_groups.csv").set_index("row")
    v["MergedShare"] = f"{100 * two.everyone['any of four']:.0f}"
    names = {
        "any of four": "Any of the four merged diagnoses",
        "anxiety": "Anxiety",
        "adhd": "ADHD",
        "behavior": "Behavior or conduct problems",
        "depression": "Depression",
    }
    names |= {
        "asthma": "Asthma",
        "headache": "Headaches or migraine",
        "share": "Share of the children",
        "mean number of diagnoses": "Diagnoses out of 15, mean",
    }
    body = []
    for key, name in names.items():
        cells = [f"{x:.1f}" if key.startswith("mean") else f"{100 * x:.0f}" for x in two.loc[key, ["larger", "smaller", "everyone"]]]
        body.append(name + ("" if key.startswith("mean") else ", \\%") + " & " + " & ".join(cells) + " \\\\")
    files["supp_merged_two"] = simple_table("lccc", [" & Larger group & Smaller group & All children \\\\"], body)
    ways = pd.read_csv(TABLES / "merged_variants.csv").query("groups == 4")
    body = [
        f"{name.capitalize()} & {scores(row)} & {'yes' if min(row[t] for t in TESTS) >= PASS else 'no'} \\\\"
        for name, row in zip(ways.way, ways.to_dict("records"), strict=True)
    ]
    files["supp_merged_ways"] = simple_table("lccccc", ["Diagnoses & Years & 2025 & 6--11 & 12--17 & Passed \\\\"], body)
    profile = pd.read_csv(TABLES / "adhd_profiles.csv")
    v |= {f"AdhdShare{w}": f"{100 * s:.0f}" for w, s in zip(("One", "Two", "Three", "Last"), profile.share, strict=True)}
    lines = [f"\\newcommand{{\\{k}}}{{{x}}}" for k, x in v.items()]
    files["merged_numbers"] = "\n".join(["% Generated by scripts/make_merged_tables.py. Do not edit by hand.", *lines])
    for name, text in files.items():
        (OUT / f"{name}.tex").write_text(text.replace("make_paper_tables", "make_merged_tables") + "\n")
    log("\n".join(lines))


if __name__ == "__main__":
    main()
