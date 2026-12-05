"""Charts for Caltrain riders and added trains, rendered from data/ alone.
usage (from the post folder): python charts/charts.py [--social]
Writes output/<name>.png, output/social-<name>-4x5.png with --social, and output/og-image.png."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
POST = HERE.parent
sys.path.insert(0, str(POST.parent))  # repo root, for style.py

import numpy as np, pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from style import BG, INK, GREY, LIGHT, COPPER, DOT, BODY, DPI, Page, font, setup_font, text_block

WATERMARK = "maxmautner.com/more-trains"
DATA, OUT = POST / "data", POST / "output"
NB = "\u00a0"
D = pd.read_csv(DATA / "stations.csv")
STEPS = pd.read_csv(DATA / "regressions_steps.csv")
VALUED = ["Bayshore", "South San Francisco", "Palo Alto"]            # labeled with their growth
LEFT_OUT = ["Tamien", "College Park", "Capitol", "Blossom Hill", "Morgan Hill", "San Martin", "Gilroy"]
M = D[~D.station.isin(LEFT_OUT)].assign(px=lambda d: 100 * d.trains_24_26, py=lambda d: 100 * d.growth_24_26)
F = STEPS[(STEPS["sample"] == "electric main line") & (STEPS.y == "growth_24_26") & (STEPS.x == "trains_24_26")].iloc[0]
assert len(M) == F.n


def line(v):
    return 100 * F.intercept + F.slope * v


def place_labels(ax, pts, k, line, r_pt, fixed=()):
    """Put each station's name beside its own point, with a thin leader when it has to sit a little away.
    Each label tries spots around its point; repeated passes move labels until none can improve. Deterministic.
    pts: [(x, y, text, size, color)]; fixed: text artists to keep clear of."""
    fig, T, px = ax.figure, ax.transData, DPI / 72
    rend = fig.canvas.get_renderer()
    P = np.array([T.transform((p[0], p[1])) for p in pts])
    size = []
    for x, y, s, z, c in pts:
        t = ax.text(x, y, s, fontproperties=font("sans", z), linespacing=1.15)
        e = t.get_window_extent(rend); size.append((e.width + 4, e.height * 0.86)); t.remove()
    fr = ax.get_window_extent(rend)
    lx = np.linspace(*ax.get_xlim(), 400)
    L = T.transform(np.column_stack([lx, line(lx)]))
    F = [t.get_window_extent(rend) for t in fixed]
    F = [(f.x0, f.y0, f.x1, f.y1) for f in F]
    r = r_pt * px
    cands = []
    for i, (w, h) in enumerate(size):
        cs = []
        for gap in (3, 9, 17, 27, 39, 53):
            for a in np.arange(0, 360, 22.5):
                ca, sa = np.cos(np.radians(a)), np.sin(np.radians(a))
                ex, ey = P[i][0] + ca * (r + gap * px), P[i][1] + sa * (r + gap * px)
                cx, cy = ex + w / 2 * np.clip(ca * 1.6, -1, 1), ey + h / 2 * np.clip(sa * 1.6, -1, 1)
                box = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
                if box[0] < fr.x0 or box[2] > fr.x1 + 6 or box[1] < fr.y0 or box[3] > fr.y1 + 6:
                    continue
                c = gap * 0.05 + (0 if a in (0, 180) else 0.15)
                c += 6 * sum(box[0] - r < q[0] < box[2] + r and box[1] - r < q[1] < box[3] + r for j, q in enumerate(P) if j != i)
                c += 2 * any((L[:, 0] > box[0]) & (L[:, 0] < box[2]) & (L[:, 1] > box[1]) & (L[:, 1] < box[3]))
                c += 40 * sum(hit(box, f) for f in F)
                dist = [np.hypot(q[0] - np.clip(q[0], box[0], box[2]), q[1] - np.clip(q[1], box[1], box[3])) for q in P]
                c += 15 * (gap <= 9 and min(np.delete(dist, i)) < dist[i] + 5)   # nearer another dot: ambiguous
                near = (np.clip(P[i][0], box[0], box[2]), np.clip(P[i][1], box[1], box[3]))
                cs.append((c, box, near, gap))
        cands.append(cs)
    for i, cs in enumerate(cands):       # a leader must not run over another station's dot
        cands[i] = [(c[0] + (6 * sum(seg_dist(q, P[i], c[2]) < r for j, q in enumerate(P) if j != i) if c[3] > 9 else 0), *c[1:]) for c in cs]
    # cost of every candidate against every other, once, then coordinate descent from several starts
    own = np.repeat(np.arange(len(cands)), [len(cs) for cs in cands])
    flat = [c for cs in cands for c in cs]
    base = np.array([c[0] for c in flat])
    B, E, S = np.array([c[1] for c in flat]), np.array([c[2] for c in flat], float), P[own]
    M = 14.0 * ((B[:, None, 0] < B[None, :, 2]) & (B[None, :, 0] < B[:, None, 2])
                & (B[:, None, 1] < B[None, :, 3]) & (B[None, :, 1] < B[:, None, 3]))
    over = np.zeros(M.shape, bool)       # row's leader passes under column's label
    for t in np.linspace(0.2, 0.95, 8):
        q = S + t * (E - S)
        over |= ((q[:, None, 0] > B[None, :, 0]) & (q[:, None, 0] < B[None, :, 2])
                 & (q[:, None, 1] > B[None, :, 1]) & (q[:, None, 1] < B[None, :, 3]))
    M += 8.0 * over + 8.0 * over.T
    o = lambda p, q, s_: (q[..., 0] - p[..., 0]) * (s_[..., 1] - p[..., 1]) - (q[..., 1] - p[..., 1]) * (s_[..., 0] - p[..., 0])
    s1, e1, s2, e2 = S[:, None], E[:, None], S[None], E[None]
    M += 8.0 * ((o(s1, e1, s2) * o(s1, e1, e2) < 0) & (o(s2, e2, s1) * o(s2, e2, e1) < 0))
    M[own[:, None] == own[None]] = 0
    groups = [np.flatnonzero(own == i) for i in range(len(cands))]
    rng, best = np.random.default_rng(0), (np.inf, None)
    for start in range(300):
        sel = np.array([g[base[g].argmin()] if start == 0 else rng.choice(g) for g in groups])
        for _ in range(30):
            before = sel.copy()
            for i in rng.permutation(len(groups)):
                g = groups[i]
                sel[i] = g[(base[g] + M[g][:, sel].sum(axis=1) - M[g, sel[i]]).argmin()]
            if (sel == before).all():
                break
        total = base[sel].sum() + M[np.ix_(sel, sel)].sum() / 2
        if total < best[0]:
            best = (total, sel.copy())
    pick = [flat[i] for i in best[1]]
    inv = T.inverted()
    left = 0
    for i, (x, y, s, z, c) in enumerate(pts):
        b = pick[i][1]
        left += sum(hit(b, o[1]) for j, o in enumerate(pick) if j > i)
        if pick[i][3] > 9:
            q = inv.transform(pick[i][2])
            ax.plot([x, q[0]], [y, q[1]], color=GREY, lw=0.8, zorder=3)
        cx, cy = inv.transform(((b[0] + b[2]) / 2, (b[1] + b[3]) / 2))
        ax.text(cx, cy, s, ha="center", va="center", fontproperties=font("sans", z), color=c, zorder=6, linespacing=1.15,
                path_effects=[pe.withStroke(linewidth=2.5, foreground=BG)])
    if left:
        print("overlapping labels left:", left)


def hit(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def seg_dist(q, a, b):
    a, b, q = map(np.asarray, (a, b, q))
    v = b - a
    t = np.clip(np.dot(q - a, v) / max(np.dot(v, v), 1e-9), 0, 1)
    return np.hypot(*(q - a - t * v))


def draw(ax, k, xticks, yticks):
    """Axes, fitted line in copper and one dot per station."""
    ax.set_facecolor(BG)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xlim(-4, 84); ax.set_ylim(0, 188)
    ax.set_xticks(xticks); ax.set_xticklabels([f"+{t}%" if t else "0%" for t in xticks])
    ax.set_yticks(yticks); ax.set_yticklabels([f"+{t}%" if t else "0%" for t in yticks])
    ax.grid(color=LIGHT, lw=1); ax.set_axisbelow(True)
    ax.tick_params(colors=GREY, labelsize=13 * k, length=0, pad=7)
    xs = np.array([-4, 84.0])
    ax.plot(xs, line(xs), color=COPPER, lw=4 * k, zorder=2)
    for s in M.itertuples():
        ax.scatter([s.px], [s.py], s=75 * k, color=INK, edgecolor=BG, linewidth=1.5, zorder=4)


def trains(fmt, name):
    pg = Page(fmt, "Caltrain rider growth and added trains, by station",
              "Growth since the last months of diesel trains, against trains added when electric service began in September 2024",
              "Stations that got more trains gained more riders.",
              f"Riders: average Tuesday\u2013Thursday boardings, Caltrain ridership reports, FY{NB}2024 (November{NB}2023\u2013June{NB}2024) and "
              f"FY{NB}2026 (July{NB}2025\u2013June{NB}2026), estimated from ticket sales. Caltrain raised its estimate of trips per monthly pass in "
              "January 2025, which lifts growth everywhere. Trains: weekday stops in Caltrain\u2019s 2024 city handouts. Caltrain chose where to add "
              f"trains. Leaves out Tamien, cut by bridge work, and 6 stations with 8 or fewer trains a day. Line: least squares, R\u00b2 = {F.r2:.2f}, {F.n:.0f} stations.",
              WATERMARK)
    k = pg.k
    top, bottom = 1 - pg.top / pg.H - 0.012, pg.bottom / pg.H + (0.07 if fmt == "blog" else 0.085)
    ax = pg.fig.add_axes([0.15, bottom, 0.805, top - bottom])
    draw(ax, k, [0, 20, 40, 60, 80], [0, 50, 100, 150])
    ax.set_xlabel("Growth in weekday trains stopping at the station", color=GREY, fontproperties=font("sans", 13.5 * k), labelpad=8)
    ax.set_ylabel("Growth in weekday riders", color=GREY, fontproperties=font("sans", 13.5 * k), labelpad=8)
    pts = []
    for s in M.sort_values("riders_2019", ascending=False).itertuples():
        val = s.station in VALUED
        pts.append((s.px, s.py, f"{s.station} +{s.py:.0f}%" if val else s.station, (14 if val else 11) * k, INK if val else BODY))
    pg.fig.canvas.draw()
    r2 = ax.text(82, line(82) - 42, f"R\u00b2 = {F.r2:.2f}", color=INK, ha="right", va="center", fontproperties=font("sans", 14 * k))
    place_labels(ax, pts, k, line, 4.5 * k, fixed=[r2])
    pg.save(OUT / name)


def draw_peers(ax, d, k, every=True, few=False):
    """Every US rail system as a thin line, Caltrain in copper, a few peers named at the right edge."""
    ax.set_facecolor(BG)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xlim(pd.Timestamp("2019-12-01"), d.date.max()); ax.set_ylim(0, 112)
    ax.set_yticks([0, 25, 50, 75, 100]); ax.set_yticklabels(["0", "25%", "50%", "75%", "100%"])
    yrs = [pd.Timestamp(f"{y}-01-01") for y in range(2020, 2027)]
    ax.set_xticks(yrs); ax.set_xticklabels([str(t.year) if every or t.year % 2 == 0 else "" for t in yrs])
    ax.tick_params(colors=GREY, labelsize=13 * k, length=0, pad=7)
    ax.grid(axis="y", color=LIGHT, lw=1); ax.set_axisbelow(True)
    if not few:
        ax.set_ylabel("Trips as a share of 2019", color=GREY, fontproperties=font("sans", 13 * k), labelpad=6)
    named = {"BART": "BART", "Metro-North (New York)": "Metro-North\n(New York)", "Metra (Chicago)": "Metra (Chicago)",
             "Metrolink (Los Angeles)": "Metrolink\n(Los Angeles)"}
    if few:                  # preview image: only the 2 names that fit
        named = {"BART": "BART"}
    ends = []
    for sys_, g in d.groupby("system"):
        g = g.sort_values("date")
        hot, nm = sys_ == "Caltrain", sys_ in named
        c, lw, z = (COPPER, 4.5, 6) if hot else (INK, 2.4, 5) if sys_ == "BART" else ("#8a8680", 1.8, 4) if nm else (DOT, 1.1, 2)
        ax.plot(g.date, g.pct_of_2019, color=c, lw=lw * k, zorder=z, solid_capstyle="round")
        if hot or nm:
            ends.append([g.pct_of_2019.iloc[-1], "Caltrain" if hot else named[sys_], hot, sys_ == "BART"])
    e = pd.Timestamp("2024-09-21")
    ax.plot([e, e], [0, 100], color=GREY, lw=1.1, ls=(0, (4, 3)), zorder=3)
    ax.text(e - pd.Timedelta(days=25), 2.5, "Caltrain\u2019s electric\nservice begins", ha="right", va="bottom", color=BODY,
            fontproperties=font("sans", 12 * k), linespacing=1.25, path_effects=[pe.withStroke(linewidth=3, foreground=BG)], zorder=7)
    for v, label, hot, bart in ends:
        dy = {"Metrolink\n(Los Angeles)": -2.2, "BART": 1.2}.get(label, 0)
        ax.annotate(f"{label} {v:.0f}%", (d.date.max(), v), xytext=(8, dy * 4 * k), textcoords="offset points", ha="left", va="center",
                    color=INK if hot or bart else BODY, fontproperties=font("sans", (18 if hot else 14.5 if bart else 12) * k), linespacing=1.15, annotation_clip=False)


def peers(fmt, name):
    d = pd.read_csv(DATA / "peers.csv", parse_dates=["date"])
    n = d.key.nunique()
    pg = Page(fmt, "US rail ridership since the pandemic, as a share of 2019",
              "Trips over the previous 12 months on each commuter railroad and subway system, as a percentage of its trips in 2019",
              "Caltrain and BART were level in mid-2024. Then Caltrain\u2019s electric trains arrived.",
              f"Source: Federal Transit Administration, National Transit Database monthly data through {d.date.max():%B %Y}. Lines: the {n} commuter rail "
              "and subway systems with 4 million or more trips in 2019. Includes weekends. Many agencies, Caltrain included, estimate trips from "
              "sampled counts, and the latest year is not final. Caltrain\u2019s own count, from ticket sales, is lower: "
              "67% of pre-pandemic trips in the year to June 2026, against 80% here.",
              WATERMARK)
    k = pg.k
    top, bottom = 1 - pg.top / pg.H - 0.012, pg.bottom / pg.H + (0.05 if fmt == "blog" else 0.06)
    ax = pg.fig.add_axes([0.13, bottom, 0.61, top - bottom])
    draw_peers(ax, d, k, every=fmt == "blog")
    pg.save(OUT / name)


def fares(fmt, name):
    """Fares as a share of operating costs, the same systems and style as peers()."""
    d = pd.read_csv(DATA / "fares.csv")
    w = d.pivot(index="year", columns="system", values="fare_share")
    c = w["Caltrain"]
    assert w.loc[2019].idxmax() == "Caltrain"                     # the takeaway
    pg = Page(fmt, "Share of US rail operating costs paid by fares",
              "Fares as a percentage of the cost of running each commuter railroad and subway system, fiscal years 2015 to 2025",
              f"Caltrain\u2019s fares covered the largest share in 2019. By 2025 they covered {c[2025]:.0f}%.",
              f"Source: Federal Transit Administration, National Transit Database, Time Series 2.1. Lines: the {w.shape[1]} commuter rail and subway systems "
              "with 4 million or more trips in 2019. Operating costs leave out construction and new trains. Denver opened in 2016; San Juan has not reported 2025 fares. "
              "Caltrain\u2019s own report puts fares at 37% of costs in August\u2013October 2026, against 79% in the same months of 2019.",
              WATERMARK)
    k = pg.k
    top, bottom = 1 - pg.top / pg.H - 0.012, pg.bottom / pg.H + (0.075 if fmt == "blog" else 0.085)
    ax = pg.fig.add_axes([0.13, bottom, 0.61, top - bottom])
    ax.set_facecolor(BG)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xlim(2015, 2025); ax.set_ylim(0, 84)
    ax.set_xticks([2015, 2017, 2019, 2021, 2023, 2025]); ax.set_yticks([0, 20, 40, 60, 80]); ax.set_yticklabels(["0", "20%", "40%", "60%", "80%"])
    ax.tick_params(colors=GREY, labelsize=13 * k, length=0, pad=7)
    ax.grid(axis="y", color=LIGHT, lw=1); ax.set_axisbelow(True)
    ax.set_ylabel("Share of operating costs paid by fares", color=GREY, fontproperties=font("sans", 13 * k), labelpad=6)
    ax.set_xlabel("Fiscal year", color=GREY, fontproperties=font("sans", 13 * k), labelpad=6)
    named = {"New York City subway": ("New York City\nsubway", 0), "Long Island Rail Road": ("Long Island\nRail Road", 4.6), "Metra (Chicago)": ("Metra (Chicago)", -1.5)}
    for sys_ in w:
        hot, nm = sys_ == "Caltrain", sys_ in named
        col, lw, z = (COPPER, 4.5, 6) if hot else (INK, 2.4, 5) if sys_ == "BART" else ("#8a8680", 1.8, 4) if nm else (DOT, 1.1, 2)
        ax.plot(w.index, w[sys_], color=col, lw=lw * k, zorder=z, solid_capstyle="round")
        if nm:
            txt, dy = named[sys_]
            ax.text(2025.25, w[sys_][2025] + dy, f"{txt} {w[sys_][2025]:.0f}%", ha="left", va="center", color=BODY, fontproperties=font("sans", 12 * k), linespacing=1.15, clip_on=False)
    ax.text(2025.25, c[2025] + 0.9, f"Caltrain {c[2025]:.0f}%", ha="left", va="center", color=INK, fontproperties=font("sans", 18 * k), clip_on=False)
    ax.text(2025.25, w["BART"][2025] - 4.2, f"BART {w['BART'][2025]:.0f}%", ha="left", va="center", color=INK, fontproperties=font("sans", 14.5 * k), clip_on=False)
    ax.scatter([2019], [c[2019]], s=90 * k, color=COPPER, edgecolor=BG, linewidth=1.5, zorder=7)
    ax.text(2019.25, c[2019] + 1.2, f"{c[2019]:.0f}% in 2019", ha="left", va="center", color=INK, fontproperties=font("sans", 15 * k), zorder=7,
            path_effects=[pe.withStroke(linewidth=3, foreground=BG)])
    pg.save(OUT / name)


def og_image(name):
    fig = plt.figure(figsize=(8, 4.2), dpi=DPI, facecolor=BG)
    text_block(fig, 0.05, 0.92, "US rail ridership\nsince the pandemic", font("serif", 25), INK, linespacing=1.15)
    text_block(fig, 0.05, 0.62, "Trips in the past 12 months\nas a share of 2019, on 29\nrailroads and subways", font("sans", 12.5), BODY, linespacing=1.35)
    fig.text(0.05, 0.06, WATERMARK, fontproperties=font("sans", 11), color=GREY, va="bottom")
    ax = fig.add_axes([0.46, 0.11, 0.36, 0.83])
    draw_peers(ax, pd.read_csv(DATA / "peers.csv", parse_dates=["date"]), 0.75, every=False, few=True)
    fig.savefig(OUT / name, facecolor=BG)
    plt.close(fig)


CHARTS = [("us-rail-recovery", peers), ("trains-vs-riders", trains), ("fares-share-of-costs", fares)]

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
