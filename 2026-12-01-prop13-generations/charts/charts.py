"""Charts for the Prop 13 generations post, rendered from data/ alone.
usage (from the post folder): python charts/charts.py [--social]
Writes output/<name>.png, output/social-<name>-4x5.png with --social, and output/og-image.png."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
POST = HERE.parent
sys.path.insert(0, str(POST.parent))  # repo root, for style.py

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from style import BG, INK, GREY, LIGHT, COPPER, BODY, DPI, Page, font, setup_font, style_axes, text_block

WATERMARK = "maxmautner.com/prop-13-age"
DATA, OUT = POST / "data", POST / "output"
Z = 1.645
AGES = ["Under 35", "35-44", "45-54", "55-64", "65-74", "75-84", "85+"]
AGE_TICKS = ["Under\n35", "35–44", "45–54", "55–64", "65–74", "75–84", "85+"]
OTHER = "#b9b3a8"     # comparison states: recessive
PUMS = ("Source: U.S. Census Bureau, American Community Survey Public Use Microdata Sample, 2020–2024 "
        "5-year file; owner-occupied homes")


def axes(pg, left, width, top_pad=0.03, bottom_pad=0.075):
    return pg.fig.add_axes([left, pg.bottom / pg.H + bottom_pad, width,
                            1 - (pg.top + pg.bottom) / pg.H - top_pad - bottom_pad])


def axis_titles(ax, k, x, y):
    if x: ax.set_xlabel(x, color=GREY, fontproperties=font("sans", 14 * k), labelpad=10)
    if y: ax.set_ylabel(y, color=GREY, fontproperties=font("sans", 14 * k), labelpad=10)


# ---------------------------------------------------------------- 1. tax rate by age
def tax_rate(fmt, name):
    t = pd.read_csv(DATA / "tax_rate_by_age.csv")
    ca = t[t.state == "California"].set_index("age").loc[AGES]
    n_ca, n_all = int(ca.n.sum()), int(t.n.sum())
    pg = Page(fmt, "Property tax rate by homeowner’s age, California and six other high-cost states, "
                   "2020–2024",
              "Median property tax as a share of home value, compared with what homeowners under 35 pay in the "
              "same state (= 100%)",
              "",
              f"{PUMS}: {n_ca:,} sample households in California, {n_all - n_ca:,} in the other six states. "
              f"California’s median rate is {ca.rate_pct['Under 35']:.2f}% of home value for owners under 35 "
              f"and {ca.rate_pct['85+']:.2f}% for owners 85 and older. Home values are owners’ own estimates. "
              "Age is the age of the head of household. Oregon also limits property taxes, but its limit stays with "
              "the home when it sells, so new buyers pay about the same rate as longtime owners. "
              "Shading shows the 90% margin of error.", WATERMARK)
    k = pg.k
    ax = axes(pg, 0.15, 0.56 if fmt == "blog" else 0.53, bottom_pad=0.115)
    style_axes(ax, k)
    x = np.arange(len(AGES))
    ends = {}
    for st, d in t[t.state != "California"].groupby("state"):
        d = d.set_index("age").loc[AGES]
        ax.plot(x, d.rel_to_under35_pct, color=OTHER, lw=2 * k, zorder=2, solid_capstyle="round")
        ends[st] = d.rel_to_under35_pct.iloc[-1]
    y = ca.rel_to_under35_pct.to_numpy(); m = Z * ca.rel_se.to_numpy()
    ax.fill_between(x, y - m, y + m, color=COPPER, alpha=0.22, lw=0, zorder=3)
    ax.plot(x, y, color=COPPER, lw=4 * k, zorder=4, marker="o", ms=7 * k, solid_capstyle="round")
    ax.set_xlim(-0.2, len(AGES) - 0.8)
    ax.set_ylim(55, 108)
    ax.set_yticks([60, 70, 80, 90, 100, 110]); ax.set_yticklabels([f"{v}%" for v in [60, 70, 80, 90, 100, 110]])
    ax.set_xticks(x); ax.set_xticklabels(AGE_TICKS, linespacing=1.1)
    axis_titles(ax, k, "Age of homeowner", "Tax rate compared with owners under 35")
    # direct labels in the clear space right of the plot
    lx = len(AGES) - 1 + 0.25
    f = font("sans", 14 * k)
    ax.text(lx, y[-1], f"California\n{y[-1]:.0f}%", color=COPPER, fontproperties=font("sans", 15 * k),
            fontweight="bold", va="center", ha="left", clip_on=False, linespacing=1.2)
    ax.text(lx, ends["New York"], f"New York\n{ends['New York']:.0f}%", color=BODY, fontproperties=f,
            va="center", ha="left", clip_on=False, linespacing=1.2)
    ax.text(lx, ends["Colorado"] - (2.5 if fmt == "blog" else 4.5), f"Colorado {ends['Colorado']:.0f}%", color=BODY, fontproperties=f,
            va="center", ha="left", clip_on=False)
    flat = ["Oregon", "New Jersey", "Washington", "Massachusetts"]
    ax.text(lx, 101, "Oregon, New Jersey,\nWashington,\nMassachusetts\n99–102%", color=BODY,
            fontproperties=f, va="center", ha="left", clip_on=False, linespacing=1.2)
    pg.save(OUT / name)


# ---------------------------------------------------------------- og image
def og_image(name):
    t = pd.read_csv(DATA / "tax_rate_by_age.csv")
    ca = t[t.state == "California"].set_index("age").loc[AGES]
    fig = plt.figure(figsize=(8, 4.2), dpi=DPI, facecolor=BG)
    less = 100 - ca.rel_to_under35_pct["85+"]
    text_block(fig, 0.05, 0.86, f"California\nhomeowners 85+\npay a {less:.0f}% lower\nproperty tax rate\nthan "
                                "owners\nunder 35.", font("serif", 25), INK, linespacing=1.15)
    fig.text(0.05, 0.06, WATERMARK, fontsize=11, color=GREY, va="bottom")
    ax = fig.add_axes([0.56, 0.16, 0.30, 0.72])
    style_axes(ax, 0.7)
    x = np.arange(len(AGES))
    for st, d in t[t.state != "California"].groupby("state"):
        ax.plot(x, d.set_index("age").loc[AGES].rel_to_under35_pct, color=OTHER, lw=1.5)
    ax.plot(x, ca.rel_to_under35_pct, color=COPPER, lw=3, marker="o", ms=4)
    ax.set_ylim(50, 110); ax.set_xlim(-0.2, 6.2)
    ax.set_yticks([60, 80, 100]); ax.set_yticklabels(["60%", "80%", "100%"])
    ax.set_xticks([0, 6]); ax.set_xticklabels(["Under 35", "85+"])
    ax.text(6.3, ca.rel_to_under35_pct["85+"], "California", color=COPPER, fontsize=10, va="center",
            fontweight="bold")
    ax.text(6.3, 101, "6 other\nstates", color=GREY, fontsize=10, va="center")
    fig.savefig(OUT / name, facecolor=BG)
    plt.close(fig)


# ---------------------------------------------------------------- 2. births and deaths
DEATH_C = "#5f6f7a"


def births_deaths(fmt, name):
    END = 2045                                  # the state projects to 2070; stop soon after the lines cross
    t = pd.read_csv(DATA / "births_deaths.csv").sort_values("year")
    t = t[t.year <= END].copy()
    t["b"] = t.births / 1e3; t["d"] = t.deaths / 1e3
    est = t[~t.source.str.contains("projection")]
    last_est = int(est.year.max())
    cross = int(t[t.deaths > t.births].year.min())
    pk = t.loc[t.births.idxmax()]
    pg = Page(fmt, f"Births and deaths in California each year, 1971\u2013{END}",
              f"Number of births and deaths each year. From {last_est + 1} on, the state\u2019s official "
              "projections.",
              "",
              "Source: California Department of Finance, population estimates and components of change (reports "
              f"E-6 and E-2, 1971\u2013{last_est}) and projections (report P-CC, 2024 baseline, "
              f"{last_est + 1}\u2013{END}). Each year runs July 1 to June 30 and is labeled by the year it ends. "
              "July 2019 to June 2020 is not shown: it falls between two of these reports.", WATERMARK)
    k = pg.k
    ax = axes(pg, 0.16, 0.62 if fmt == "blog" else 0.58, bottom_pad=0.08)
    style_axes(ax, k)
    ax.axvspan(last_est + 0.5, END, color=LIGHT, alpha=0.35, lw=0, zorder=0)
    ax.text((last_est + 0.5 + END) / 2, 668, "Projected", color=GREY, fontproperties=font("sans", 14 * k), ha="center",
            va="top")

    def draw(col, c, lw):
        for seg in (t[t.year <= 2019], t[(t.year >= 2021) & (t.year <= last_est)]):
            ax.plot(seg.year, seg[col], color=c, lw=lw * k, zorder=3, solid_capstyle="round")
        prj = t[t.year >= last_est]
        ax.plot(prj.year, prj[col], color=c, lw=lw * k, zorder=3, ls=(0, (4, 2)), dash_capstyle="round")

    draw("d", DEATH_C, 3.5)
    draw("b", COPPER, 4)
    r = t[t.year == cross].iloc[0]
    y0 = (r.b + r.d) / 2
    ax.plot([cross], [y0], marker="o", ms=11 * k, mfc=BG, mec=INK, mew=1.8, zorder=6)
    ax.annotate(f"{cross}: more deaths\nthan births", xy=(cross, y0), xytext=(cross, 160),
                color=INK, fontproperties=font("sans", 14 * k), ha="center", va="top", linespacing=1.2,
                arrowprops=dict(arrowstyle="-", color=INK, lw=1.2), zorder=6)
    ax.plot([pk.year], [pk.b], marker="o", ms=7 * k, color=COPPER, zorder=5)
    ax.text(pk.year, pk.b + 14, f"Peak: {pk.births:,.0f}\nbirths in {int(pk.year)}", color=COPPER,
            fontproperties=font("sans", 14 * k), ha="center", va="bottom", linespacing=1.2)
    now = t[t.year == last_est].iloc[0]
    ax.plot([last_est], [now.b], marker="o", ms=7 * k, color=COPPER, zorder=5)
    ax.annotate(f"{now.births:,.0f}\nin {last_est}", xy=(last_est, now.b), xytext=(2009, 440), color=COPPER,
                fontproperties=font("sans", 14 * k), ha="center", va="top", linespacing=1.2,
                arrowprops=dict(arrowstyle="-", color=COPPER, lw=1.2, shrinkB=6))
    cv = t[t.year == 2021].iloc[0]
    ax.text(2020, cv.d - 12, "COVID-19", color=DEATH_C, fontproperties=font("sans", 13 * k), ha="right",
            va="top")
    end = t.iloc[-1]
    f = font("sans", 15 * k)
    ax.text(END + 0.9, end.d - 12, f"Deaths\n{end.d:.0f},000", color=DEATH_C, fontproperties=f, va="bottom", ha="left",
            clip_on=False, linespacing=1.2)
    ax.text(END + 0.9, end.b + 12, f"Births\n{end.b:.0f},000", color=COPPER, fontproperties=f, va="top", ha="left",
            clip_on=False, linespacing=1.2)
    ax.set_xlim(1970, END); ax.set_ylim(0, 680)
    ax.set_yticks([0, 200, 400, 600]); ax.set_yticklabels(["0", "200,000", "400,000", "600,000"])
    ax.set_xticks([1970, 1980, 1990, 2000, 2010, 2020, 2030, 2040])
    axis_titles(ax, k, "Year ending June 30", "Births or deaths per year")
    pg.save(OUT / name)


# ---------------------------------------------------------------- 3. turnout by age
def turnout(fmt, name):
    t = pd.read_csv(DATA / "turnout_by_age.csv")
    n = t.groupby("year").n.sum()
    pg = Page(fmt, "Share of California citizens who voted, by age, 2022 and 2024",
              "Percent of adult citizens in each age group who said they voted in the November election",
              "",
              "Source: U.S. Census Bureau, Current Population Survey Voting and Registration Supplement, Table 4c: "
              f"{n[2022]:,} California citizens 18 and older surveyed in 2022 and {n[2024]:,} in 2024, at least "
              f"{t.n.min()} in each age group. Turnout is what people reported, which runs higher than official "
              "counts. Shading shows the 90% margin of error.", WATERMARK)
    k = pg.k
    ax = axes(pg, 0.14, 0.60, bottom_pad=0.085)
    style_axes(ax, k)
    x = np.arange(5)
    for y, c, lw, lab in [(2024, "#5f6f7a", 3, "2024: elected\na president"), (2022, COPPER, 4, "2022: elected\na governor")]:
        d = t[t.year == y]
        v, m = d.turnout_pct.to_numpy(), d.moe90.to_numpy()
        ax.fill_between(x, v - m, v + m, color=c, alpha=0.18, lw=0, zorder=2)
        ax.plot(x, v, color=c, lw=lw * k, marker="o", ms=7 * k, zorder=4, solid_capstyle="round")
        up = y == 2024
        ax.text(0.15, v[0] - (5 if up else 2), f"{v[0]:.0f}%", color=c, ha="left", va="top",
                fontproperties=font("sans", 16 * k))
        ax.text(4.2, v[-1] + (-1.5 if up else 1.5), f"{v[-1]:.0f}%\n{lab}", color=c, ha="left",
                va="bottom" if up else "top", fontproperties=font("sans", 14 * k), linespacing=1.2, clip_on=False)
    ax.set_xlim(-0.3, 4.1); ax.set_ylim(0, 90)
    ax.set_yticks([0, 20, 40, 60, 80]); ax.set_yticklabels(["0%", "20%", "40%", "60%", "80%"])
    ax.set_xticks(x); ax.set_xticklabels(["18\u201324", "25\u201334", "35\u201344", "45\u201364", "65+"])
    axis_titles(ax, k, "Age", "Citizens who voted")
    pg.save(OUT / name)


# ---------------------------------------------------------------- 4. children and people 65+
def children_seniors(fmt, name):
    END = 2040                                  # the state projects to 2070; stop soon after the lines cross
    t = pd.read_csv(DATA / "dof_under18_65plus.csv").sort_values("year").set_index("year").loc[:END]
    kids, old = t.under18 / 1e6, t.age65plus / 1e6
    last = int(t.index[t.source == "DOF estimate"].max())
    cross = int(t.index[old > kids].min())
    pg = Page(fmt, f"Number of children and people 65 and older in California, 1970\u2013{END}",
              f"Children are under 18. Figures through {last} are state estimates; later years are the state\u2019s "
              "official projections.",
              "",
              "Sources: California Department of Finance, population estimates by single year of age (1970\u20132019, "
              "from a separate report for each decade) and Report P-2B, 2024 baseline (2020 on). Population on July 1 "
              "of each year.", WATERMARK)
    k = pg.k
    ax = axes(pg, 0.12, 0.70, bottom_pad=0.085)
    style_axes(ax, k)
    ax.axvspan(last + 0.5, END, color=LIGHT, alpha=0.35, lw=0, zorder=0)
    ax.text((last + 0.5 + END) / 2, 11.3, "Projected", color=GREY, fontproperties=font("sans", 14 * k), ha="center",
            va="top")
    f = font("sans", 15 * k)
    for v, c, lw, lab in [(kids, "#5f6f7a", 3.5, "Children"), (old, COPPER, 4, "People 65 and older")]:
        ax.plot(v.loc[:last].index, v.loc[:last], color=c, lw=lw * k, zorder=3, solid_capstyle="round")
        ax.plot(v.loc[last:].index, v.loc[last:], color=c, lw=lw * k, zorder=3, ls=(0, (4, 2)), dash_capstyle="round")
        ax.text(1970, v.loc[1970:1982].max() + 0.45, f"{lab}\n{v[1970]:.1f} million", color=c, fontproperties=f,
                ha="left", va="bottom", linespacing=1.2)
        ax.plot([last], [v[last]], marker="o", ms=8 * k, color=c, zorder=5)
        ax.text(last - 1.6, v[last] + (-0.35 if v is kids else 0.2), f"{last}: {v[last]:.1f} million", color=c,
                fontproperties=f, ha="right", va="center")
        ax.text(END + 0.8, v[END], f"{v[END]:.1f}\nmillion", color=c, fontproperties=f, ha="left", va="center",
                clip_on=False, linespacing=1.2)
    y0 = (kids[cross] + old[cross]) / 2
    ax.plot([cross], [y0], marker="o", ms=11 * k, mfc=BG, mec=INK, mew=1.8, zorder=6)
    ax.annotate(f"{cross}: more people\n65 and older\nthan children", xy=(cross, y0), xytext=(cross, 4.6),
                color=INK, fontproperties=font("sans", 14 * k), ha="center", va="top", linespacing=1.2,
                arrowprops=dict(arrowstyle="-", color=INK, lw=1.2, shrinkB=7), zorder=5)
    ax.set_xlim(1969, END); ax.set_ylim(0, 11.5)
    ax.set_yticks([0, 5, 10]); ax.set_yticklabels(["0", "5", "10"])
    ax.set_xticks([1970, 1980, 1990, 2000, 2010, 2020, 2030, 2040])
    axis_titles(ax, k, "Year", "Californians, in millions")
    pg.save(OUT / name)


CHARTS = [("tax-rate-by-age", tax_rate), ("births-deaths", births_deaths),
          ("turnout-by-age", turnout), ("children-and-seniors", children_seniors)]

if __name__ == "__main__":
    setup_font()
    plt.rcParams["text.parse_math"] = False
    OUT.mkdir(exist_ok=True)
    for name, fn in CHARTS:
        fn("blog", f"{name}.png")
        if "--social" in sys.argv:
            fn("social", f"social-{name}-4x5.png")
    og_image("og-image.png")
    print("wrote", sorted(q.name for q in OUT.glob("*.png")))
