"""The test of the number of groups (step 62): its figure, its table and its numbers.

Reads reports/tables/number_of_groups.csv. Writes reports/figures/results/numbers.pdf, the table
paper/generated/supp_numbers.tex and the macros of paper/generated/groups_numbers.tex. The log prints the four readings
that were fixed before the runs (docs/planned-procedure-plan.md, "a test of the number of groups").

    python scripts/make_groups_displays.py
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from _common import log  # noqa: E402
from make_main_displays import INK, REAL, ROWS, STYLE, WITH, WITHOUT, color, marker, save  # noqa: E402
from make_paper_tables import OUT, TABLES, simple_table  # noqa: E402
from make_planned_tables import PASS, TESTS  # noqa: E402
from make_rates_tables import shown, weakest, word  # noqa: E402

NONE = ("three_scales", "three_scales_linked", "smooth_linked3", "four_scales", "smooth_linked4")
SUBTYPES = ("four_groups", "eight_groups", "linked_groups", "linked_second")
MANY = ("free_scales", "free_linked3", "free_scales4", "free_linked4")
NAMES = {"autism": "Autism", "adhd": "ADHD"}
NUMBERS = range(2, 9)
SHARED = NONE[:4]


def counts(path=TABLES / "number_of_groups.csv") -> pd.DataFrame:
    """Surveys that passed all four tests, by condition, model and number of groups."""
    t = pd.read_csv(path)
    t["passed"] = (t[list(TESTS)].fillna(-1) >= PASS).all(axis=1)
    c = t.groupby(["condition", "data", "groups"]).passed.agg(["sum", "size"])
    c["percent"] = 100 * c["sum"] / c["size"]
    return c


def rate(c: pd.DataFrame, condition: str, models, groups: int) -> pd.Series:
    """Pass rates of the models that the condition has, in percent."""
    have = [m for m in models if (condition, m, groups) in c.index]
    return pd.Series({m: c.percent[condition, m, groups] for m in have})


def readings(c: pd.DataFrame) -> dict:
    out = {}
    mean = {(p, k): rate(c, p, NONE, k).mean() for p in NAMES for k in NUMBERS}
    fall = {p: rate(c, p, NONE, 4) - rate(c, p, NONE, 7) for p in NAMES}
    out["fewer groups replicate more easily"] = all(mean[p, 4] - mean[p, 7] >= 20 and (fall[p] > 0).all() for p in NAMES)
    out["numbers with at least half"] = [k for k in NUMBERS if all(mean[p, k] >= 50 for p in NAMES)]
    apart = {k: rate(c, "adhd", SHARED, k).mean() - rate(c, "autism", SHARED, k).mean() for k in range(4, 8)}
    out["points between the conditions"] = float(np.mean([abs(x) for x in apart.values()]))
    out["signed, by number"] = {k: round(float(x), 1) for k, x in apart.items()}
    out["mean without"] = {p: {k: round(float(mean[p, k]), 1) for k in NUMBERS} for p in NAMES}
    out["fall from 4 to 7"] = {p: fall[p].round(1).to_dict() for p in NAMES}
    return out


def figure(c: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(6.6, 3.5), sharey=True, layout="constrained")
    real = pd.read_csv(TABLES / "number_of_groups.csv").query("data == 'real'")
    real = real.assign(passed=(real[list(TESTS)] >= PASS).all(axis=1))
    for ax, (p, name), letter in zip(axes, NAMES.items(), "ab", strict=True):
        for m in (*NONE, *SUBTYPES):
            if (p, m, 4) not in c.index:
                continue
            one = c.loc[(p, m)]
            ax.plot(one.index, one.percent, color=color(m), linewidth=0.8, alpha=0.55, marker=marker(m), markersize=3, zorder=2)
        for models, shade, style in ((NONE, WITHOUT, "-"), (SUBTYPES, WITH, "--")):
            ax.plot(NUMBERS, [rate(c, p, models, k).mean() for k in NUMBERS], color=shade, linewidth=2.8, linestyle=style, zorder=3)
        if p == "adhd":
            own = c.loc[("adhd", "real")]
            ax.plot(own.index, own.percent, color=REAL, linewidth=1.6, marker="D", markersize=4.2, zorder=4)
        else:
            for k, ok in real[real.condition == "autism"].set_index("groups").passed.items():
                ax.plot(k, 110, marker="D", color=REAL, markerfacecolor=REAL if ok else "white", markersize=5, clip_on=False)
        ax.axhline(100, color="#bdbdbd", linewidth=0.6, zorder=0.5)
        ax.set(xlim=(1.7, 8.3), ylim=(-3, 117), xticks=list(NUMBERS), yticks=[0, 20, 40, 60, 80, 100], xlabel="Number of groups")
        ax.set_title(f"({letter}) {name}", loc="left", fontweight="bold")
        ax.grid(axis="y", color="#e2e2e2", linewidth=0.6)
        ax.set_axisbelow(True)
    axes[0].set_ylabel("% of surveys that passed")
    handles = [
        plt.Line2D([], [], color=WITHOUT, linewidth=2.8, label="Without subtypes, mean"),
        plt.Line2D([], [], color=WITH, linewidth=2.8, linestyle="--", label="With subtypes, mean"),
        plt.Line2D([], [], color=REAL, marker="D", linewidth=1.6, markersize=4.2, label="Real children"),
    ]
    legend = fig.legend(handles=handles, loc="outside lower center", ncols=3, frameon=False, fontsize=8)
    for text, shade in zip(legend.get_texts(), (INK[WITHOUT], INK[WITH], REAL), strict=True):
        text.set_color(shade)
    save(fig, "numbers")


def table(c: pd.DataFrame) -> str:
    body = []
    for p, name in NAMES.items():
        body.append(f"\\emph{{{name}}}" + " & " * len(NUMBERS) + " \\\\")
        for title, models in (("without subtypes", NONE), ("with subtypes", SUBTYPES), ("many small clusters", MANY), ("both", ("hybrid",))):
            have = [m for m in models if (p, m, 4) in c.index]
            for m in have:
                body.append(f"\\quad {ROWS[m]} & " + " & ".join(f"{c['sum'][p, m, k]}" for k in NUMBERS) + " \\\\")
            if len(have) > 1:
                body.append(f"\\quad Mean {title}, \\% & " + " & ".join(f"{rate(c, p, have, k).mean():.0f}" for k in NUMBERS) + " \\\\")
                body.append("\\addlinespace")
        real = [f"{c['sum'][p, 'real', k]}" if p == "adhd" else ("yes" if c["sum"][p, "real", k] else "no") for k in NUMBERS]
        body += ["\\quad Real children & " + " & ".join(real) + " \\\\", "\\addlinespace"]
    head = [
        f" & \\multicolumn{{{len(NUMBERS)}}}{{c}}{{Number of groups}} \\\\",
        f"\\cmidrule(lr){{2-{len(NUMBERS) + 1}}}",
        " & " + " & ".join(map(str, NUMBERS)) + " \\\\",
    ]
    return simple_table("l" + "c" * len(NUMBERS), head, body)


def evidence(c: pd.DataFrame) -> tuple[str, dict]:
    """Ratios for a pass at every number of groups, against the model without subtypes that makes the evidence weakest."""
    body, macros, tags = [], {}, {2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six", 7: "Seven", 8: "Eight"}
    for p, name in NAMES.items():
        for k in NUMBERS:
            r = rate(c, p, NONE, k)
            macros |= {f"{name}None{tags[k]}": f"{r.mean():.0f}", f"{name}None{tags[k]}Low": f"{r.min():.0f}", f"{name}None{tags[k]}High": f"{r.max():.0f}"}
            r = rate(c, p, SUBTYPES, k)
            macros |= {f"{name}With{tags[k]}": f"{r.mean():.0f}", f"{name}With{tags[k]}Low": f"{r.min():.0f}", f"{name}With{tags[k]}High": f"{r.max():.0f}"}
            if p == "adhd":
                macros[f"{name}Real{tags[k]}"] = f"{c.percent[p, 'real', k]:.0f}"
        body.append(f"\\emph{{{name}}}" + " & " * len(NUMBERS) + " \\\\")
        for m in (m for m in SUBTYPES if (p, m, 4) in c.index):
            cells = []
            for k in NUMBERS:
                pairs = {x: (int(c["sum"][p, x, k]), int(c["size"][p, x, k])) for x in (m, *NONE) if (p, x, k) in c.index}
                w = weakest(pairs[m], [pairs[x] for x in NONE if x in pairs])
                cells.append(f"{shown(w)}")
                log(f"   {name}, {m}, {k}: {shown(w)} {word(w)}")
            body.append(f"\\quad {ROWS[m]} & " + " & ".join(cells) + " \\\\")
    head = [
        f" & \\multicolumn{{{len(NUMBERS)}}}{{c}}{{Number of groups}} \\\\",
        f"\\cmidrule(lr){{2-{len(NUMBERS) + 1}}}",
        " & " + " & ".join(map(str, NUMBERS)) + " \\\\",
    ]
    return simple_table("l" + "c" * len(NUMBERS), head, body), macros


def published() -> tuple[str, str, dict]:
    """Studies that grouped people and looked for the same groups in others: autism and ADHD, other conditions, numbers."""
    t = pd.read_csv(TABLES / "published_replications.csv", dtype=str).fillna("--")
    other = t.people.str.startswith("Other")

    def listing(part: pd.DataFrame, titles: bool) -> str:
        body = []
        for people, rows in part.groupby("people", sort=False):
            if titles:
                body.append(f"\\multicolumn{{7}}{{l}}{{\\emph{{{people}}}}} \\\\")
            rows = rows.assign(order=pd.to_numeric(rows.groups, errors="coerce").fillna(99)).sort_values("order", kind="stable")
            for r in rows.itertuples():
                full = "$^{a}$" if r.read == "abstract" else ""
                body.append(f"{r.study}{full} & {r.measures} & {r.groups} & {r.first} & {r.second} & {r.test} & {r.found_again} \\\\")
        head = ["Study & Grouped by & Groups & Children$^{b}$ & Then in & How & Found again$^{c}$ \\\\"]
        ragged = ">{\\raggedright\\arraybackslash}p"
        return simple_table(f"{ragged}{{4.3cm}}{ragged}{{5.0cm}}cc{ragged}{{1.5cm}}{ragged}{{5.2cm}}c", head, body)

    n = pd.to_numeric(t.groups, errors="coerce")
    band = pd.cut(n, [1, 4, 5, 99], labels=False)
    alone = (t.team == "--") | ~t.assign(band=band).duplicated(["team", "band"], keep=False)
    macros = {"Studies": len(t), "StudiesOther": int(other.sum()), "StudiesCounted": int(n.notna().sum())}
    for tag, b in (("Few", 0), ("Five", 1), ("More", 2)):
        for kind, use in (("", band == b), ("Alone", (band == b) & alone)):
            macros |= {f"Studies{tag}{kind}": int(use.sum()), f"Studies{tag}{kind}Again": int((t.found_again[use] == "yes").sum())}
    macros |= {"StudiesAbstract": int((t.read == "abstract").sum())}
    names = [(x.study, x.doi) for x in t.sort_values("study").itertuples()]
    lines = "; ".join(f"{a}: {', '.join(d.strip().replace('_', chr(92) + '_') for d in b.split(';'))}" for a, b in names)
    (OUT / "supp_published_list.tex").write_text(lines + ".\n")
    log(f"{len(t)} studies: {macros}")
    return listing(t[~other], True), listing(t[other], False), macros


def write_published() -> dict:
    main_people, others, macros = published()
    (OUT / "supp_published.tex").write_text(main_people + "\n")
    (OUT / "supp_published_other.tex").write_text(others + "\n")
    return macros


def main() -> None:
    plt.rcParams.update(STYLE)
    c = counts()
    figure(c)
    ratios, macros = evidence(c)
    read = readings(c)
    for k, v in read.items():
        log(f"{k}: {v}")
    macros |= write_published()
    (OUT / "supp_numbers.tex").write_text(table(c) + "\n")
    (OUT / "supp_numbers_ratios.tex").write_text(ratios + "\n")
    lines = ["% Generated by scripts/make_groups_displays.py. Do not edit by hand.", *(f"\\newcommand{{\\Num{k}}}{{{v}}}" for k, v in macros.items())]
    (OUT / "groups_numbers.tex").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
