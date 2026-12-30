"""Numbers and tables for sample size, the looser check, the advice on known truth and the smooth ADHD model (steps 55 and 56)."""

from __future__ import annotations

import pandas as pd

from _common import log
from make_main_displays import CLUSTERS, ROWS, SIZE_ROWS, SUBTYPES, size_counts
from make_paper_tables import OUT, TABLES, simple_table
from make_planned_tables import load

PASS = 0.65
TESTS = ["Years", "2025", "Ages 6 to 11", "Ages 12 to 17"]
SIZES = (500, 1000, 2000, 4000, 8891, 20000)
WORDS = ("FiveHundred", "Thousand", "TwoThousand", "FourThousand", "Main", "TwentyThousand")
SHORT = {"four_groups": "Four", "eight_groups": "Eight", "linked_groups": "Linked", "free_linked3": "Many", "three_scales": "Three", "smooth_linked4": "Smooth"}
TRUTHS = {
    "four_groups": "Four simple subtypes",
    "linked_groups": "Four subtypes, linked diagnoses",
    "free_linked3": "Many small clusters",
    "three_scales": "Three dimensions",
    "smooth_linked4": "Four dimensions, both additions",
}
PLAIN = [m for m in ROWS if m not in (*SUBTYPES, *CLUSTERS, "hybrid")]


def passed(t: pd.DataFrame, tag: str = "") -> pd.Series:
    return (t[[f"{tag} {x}".strip() for x in TESTS]] >= PASS).all(axis=1)


def verdicts() -> pd.DataFrame:
    """One row per pretend-real survey and analysis: did it pass, how often did the two kept models pass, and the verdict by the fixed rules."""
    t = pd.read_csv(TABLES / "advice.csv")
    rows = []
    for (truth, survey), g in t.groupby(["truth", "survey"]):
        own = g[g.kind == "real"].iloc[[0]]
        kept = {k: g[g.kind == k] for k in ("with", "without")}
        row = {"truth": truth, "survey": survey, "lower": "with" if kept["with"].bic.iloc[0] < kept["without"].bic.iloc[0] else "without"}
        row |= {f"best {k}": v.model.iloc[0] for k, v in kept.items()}
        for tag in ("four", "bic"):
            share = {k: passed(v if tag == "four" else v[v.replicate < 20], tag).mean() for k, v in kept.items()}
            ok = bool(passed(own, tag).iloc[0])
            if ok and share["without"] <= 0.10 and share["with"] >= 0.50:
                verdict = "for"
            elif not ok and share["with"] >= 0.90 and share["without"] <= 0.50:
                verdict = "against"
            else:
                verdict = "undecided"
            rows.append(row | {"analysis": tag, "passed": ok, **share, "verdict": verdict})
    return pd.DataFrame(rows)


def main() -> None:
    v: dict[str, object] = {}
    # ---- sample size
    s = size_counts(load())
    percent = s.set_index(["analysis", "model", "children"]).percent
    for tag, name in (("four", "SizeFour"), ("bic", "SizePlan")):
        for m, short in SHORT.items():
            for n, word in zip(SIZES, WORDS, strict=True):
                v[f"{name}{short}{word}"] = f"{percent[tag, m, n]:.0f}"
    body = []
    for tag, title in (("bic", "Planned analysis"), ("four", "Always four groups")):
        body += ["\\addlinespace"] * bool(body) + [f"\\emph{{{title}}}" + " &" * len(SIZES) + " \\\\"]
        body += [f"\\quad {SIZE_ROWS[m].replace(chr(10), ' ')} & " + " & ".join(f"{percent[tag, m, n]:.0f}" for n in SIZES) + " \\\\" for m in SHORT]
    files = {"supp_sizes": simple_table("lcccccc", ["Model & " + " & ".join(f"{n:,d}" for n in SIZES) + " \\\\"], body)}

    # ---- the looser check
    p = pd.read_csv(TABLES / "profile_check.csv")
    low = p[["across years", "new children"]].min(axis=1)
    share = pd.DataFrame({m: (low >= m).groupby(p.model).sum() for m in (0.80, 0.90, 0.95)})
    for kind, names in (("None", PLAIN), ("With", SUBTYPES), ("Many", CLUSTERS)):
        for m, word in ((0.90, ""), (0.80, "Loose"), (0.95, "Strict")):
            v[f"Profile{word}{kind}Low"], v[f"Profile{word}{kind}High"] = share.loc[list(names), m].min(), share.loc[list(names), m].max()
    v["ProfileReal"] = f"{low[p.model == 'real'].iloc[0]:.2f}"
    body = [f"{name} & " + " & ".join(str(x) for x in share.loc[m]) + " \\\\" for m, name in ROWS.items()]
    body += [
        "\\addlinespace",
        "Real children (lowest correlation " + v["ProfileReal"] + ") & " + " & ".join("yes" if x else "no" for x in share.loc["real"]) + " \\\\",
    ]
    files["supp_profile_check"] = simple_table("lccc", ["Model & At least 0.80 & At least 0.90 & At least 0.95 \\\\"], body)

    # ---- the advice
    a = verdicts()
    a.round(4).to_csv(TABLES / "advice_verdicts.csv", index=False)
    count = {(t, w): g for (t, w), g in a.groupby(["truth", "analysis"])}
    body = []
    for truth, name in TRUTHS.items():
        cells = []
        for tag in ("four", "bic"):
            g = count[truth, tag]
            word = f"{SHORT[truth]}{'Always' if tag == 'four' else 'Plan'}"
            v |= {
                f"Advice{word}Passed": int(g.passed.sum()),
                f"Advice{word}Low": f"{100 * g.without.median():.0f}",
                f"Advice{word}High": f"{100 * g['with'].median():.0f}",
            }
            v |= {f"Advice{word}{x.capitalize()}": int((g.verdict == x).sum()) for x in ("for", "against", "undecided")}
            cells += [f"{g.passed.sum()}", f"{(g.verdict == 'for').sum()}", f"{(g.verdict == 'against').sum()}", f"{(g.verdict == 'undecided').sum()}"]
        g = count[truth, "four"]
        v[f"Advice{SHORT[truth]}Lower"] = int((g.lower == "with").sum())
        body.append(f"{name} & " + " & ".join(cells) + f" & {(g.lower == 'with').sum()} \\\\")
    head = [
        " & \\multicolumn{4}{c}{Always four groups} & \\multicolumn{4}{c}{Planned analysis} & Model with \\\\",
        "\\cmidrule(lr){2-5}\\cmidrule(lr){6-9}",
        " & Surveys & \\multicolumn{3}{c}{Verdict$^{a}$} & Surveys & \\multicolumn{3}{c}{Verdict$^{a}$} & subtypes \\\\",
        "\\cmidrule(lr){3-5}\\cmidrule(lr){7-9}",
        "Truth & that passed & for & against & undecided & that passed & for & against & undecided & fitted better$^{b}$ \\\\",
    ]
    files["table_advice"] = simple_table("lccccccccc", head, body)

    # ---- children with ADHD
    t = pd.read_csv(TABLES / "adhd_planned.csv")
    n = passed(t, "bic").groupby(t.data).agg(["sum", "size"])
    v |= {
        f"AdhdPlan{w}": int(n.loc[m, "sum"])
        for m, w in (("three_scales", "Three"), ("four_scales", "Four"), ("four_groups", "Simple"), ("linked_groups", "Linked"), ("smooth_linked3", "Smooth"))
    }
    checks, all_checks = pd.read_csv(TABLES / "adhd_smooth_checks.csv"), pd.read_csv(TABLES / "adhd_checks.csv")
    real = all_checks[all_checks.data == "real"].iloc[0]
    v |= {
        "AdhdSmoothGap": min(int((checks.gap <= real.gap).sum()), int((checks.gap >= real.gap).sum())),
        "AdhdSmoothBunch": min(int((checks.bunching <= real.bunching).sum()), int((checks.bunching >= real.bunching).sum())),
    }
    for name, text in files.items():
        (OUT / f"{name}.tex").write_text(text)
    (OUT / "size_numbers.tex").write_text(
        "% Generated by scripts/make_size_tables.py. Do not edit by hand.\n" + "".join(f"\\newcommand{{\\{k}}}{{{x}}}\n" for k, x in v.items())
    )
    log(a.groupby(["truth", "analysis", "verdict"]).size().to_string())
    log(str({k: str(x) for k, x in v.items()}))


if __name__ == "__main__":
    main()
