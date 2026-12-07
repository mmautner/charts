"""Charts for news crash headlines by car make, rendered from data/ alone.
usage (from the post folder): python charts/charts.py [--social]
Writes output/<name>.png, output/social-<name>-4x5.png with --social, and output/og-image.png.

Make logos are downloaded from Wikimedia on first run into logos/ (not committed: they are the makes' trademarks,
shown only to identify each make). A logo that can't be downloaded is left out; the make's name is always shown."""
import sys, time, urllib.parse, urllib.request
from pathlib import Path
HERE = Path(__file__).resolve().parent
POST = HERE.parent
sys.path.insert(0, str(POST.parent))  # repo root, for style.py

import numpy as np, pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.ticker import FixedLocator, NullLocator
from matplotlib.offsetbox import OffsetImage, AnnotationBbox
from style import BG, INK, GREY, LIGHT, BODY, COPPER, DPI, MARGIN, Page, font, setup_font, text_block, text_width

WATERMARK = "maxmautner.com/crash-headlines"
DATA, OUT = POST / "data", POST / "output"
NB = " "
R = pd.read_csv(DATA / "coverage_ratio.csv").sort_values("stories_per_100_crashes", ascending=False).reset_index(drop=True)
V = pd.read_csv(DATA / "validation.csv")
LOGO_DIR = POST / "logos"
# Wikimedia file per make: the logo Wikidata lists for the make (property P154), or the closest free file.
LOGOS = {
    "Lamborghini": ("en.wikipedia.org", "Lamborghini Logo.svg"),
    "Ferrari": ("commons.wikimedia.org", "Ferrari wordmark.svg"),
    "Tesla": ("commons.wikimedia.org", "Tesla T symbol.svg"),
    "Porsche": ("commons.wikimedia.org", "Porsche Schriftzug.svg"),
    "Jeep": ("commons.wikimedia.org", "Jeep wordmark.svg"),
    "Kia": ("commons.wikimedia.org", "KIA logo3.svg"),
    "Subaru": ("commons.wikimedia.org", "Subaru logo (transparent).svg"),
    "Volkswagen": ("commons.wikimedia.org", "Volkswagen logo 2019.svg"),
    "Ram": ("commons.wikimedia.org", "Ram Trucks 2009 wordmark.svg"),
    "Hyundai": ("commons.wikimedia.org", "Hyundai Motor Company logo.svg"),
    "Ford": ("commons.wikimedia.org", "Ford logo flat.svg"),
    "Honda": ("commons.wikimedia.org", "Honda logo.svg"),
    "Buick": ("commons.wikimedia.org", "Buick logo 1980.png"),
    "Dodge": ("commons.wikimedia.org", "Dodge 2022 logo.svg"),
    "Chrysler": ("commons.wikimedia.org", "Chrysler brand logo 2026.svg"),
    "Nissan": ("commons.wikimedia.org", "Nissan brand wordmark.svg"),
    "Toyota": ("commons.wikimedia.org", "Toyota.svg"),
    "Chevrolet": ("commons.wikimedia.org", "Chevrolet-logo.png"),
    "GMC": ("commons.wikimedia.org", "Gmc brand logo.png"),
}


def logo(make):
    """The make's logo as an RGBA array cropped to its visible part, or None."""
    path = LOGO_DIR / f"{make}.png"
    if not path.exists():
        host, file = LOGOS[make]
        url = f"https://{host}/wiki/Special:FilePath/{urllib.parse.quote(file.replace(' ', '_'))}?width=600"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "charts-script/1.0 (chart rendering)"})
            LOGO_DIR.mkdir(exist_ok=True)
            path.write_bytes(urllib.request.urlopen(req, timeout=30).read())
            time.sleep(1)
        except Exception:
            print(f"Could not download the {make} logo; leaving it out.")
            return None
    from PIL import Image
    a = np.asarray(Image.open(path).convert("RGBA")).astype(float) / 255
    ys, xs = np.where(a[..., 3] > 0.05)
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def label_column(fig, ax, makes, x0, box_w, name_fp, gap=0.12, labels=None, colors=None, max_h=None):
    """Left of the plot, one row per make: the logo (fitted to box_w inches wide and 80% of the row height),
    then the make name, left-aligned. x0: inches from the left edge of the figure."""
    W = fig.get_figwidth()
    pos = ax.get_position()
    pitch = pos.height * fig.get_figheight() / len(makes)
    box_h = min(0.8 * pitch, max_h or 9)
    for i, m in enumerate(makes):
        img = logo(m)
        if img is not None:
            h, w = img.shape[:2]
            ob = OffsetImage(img, zoom=min(box_w * 72 / w, box_h * 72 / h), resample=True)
            ax.add_artist(AnnotationBbox(ob, ((x0 + box_w / 2) / W, i), xycoords=("figure fraction", "data"),
                                         frameon=False, annotation_clip=False))
        ax.annotate(labels[i] if labels else m, ((x0 + box_w + gap) / W, i), xycoords=("figure fraction", "data"),
                    ha="left", va="center", fontproperties=name_fp, color=colors[i] if colors else BODY,
                    annotation_clip=False, linespacing=1.1)


def plot_left(x0, box_w, name_fp, W, gap=0.12, pad=0.2):
    """Figure fraction where the plot starts, after the logo and name columns."""
    return (x0 + box_w + gap + max(text_width(m, name_fp) for m in R.make) + pad) / W


def fmt(v):
    return f"{v:,.0f}" if v >= 10 else f"{v:.1f}" if v >= 1 else f"{v:.2f}"


def tick(v):
    return f"{v:,.0f}" if v >= 1 else f"{v:g}"


def r_(make, col):
    return R.set_index("make").loc[make, col]


def dots(ax, k, d, ticks, labels=True, name_size=15, val_size=13):
    """One row per make: 90% interval line, dot, value."""
    ax.set_facecolor(BG)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xscale("log")
    ax.set_xlim(ticks[0] * 0.55, ticks[-1] * 4.5)
    n = len(d)
    ax.set_ylim(n - 0.4, -0.6)
    ax.xaxis.set_major_locator(FixedLocator(ticks)); ax.xaxis.set_minor_locator(NullLocator())
    ax.set_xticklabels([tick(t) for t in ticks])
    ax.set_yticks(range(n)); ax.set_yticklabels(d.make if labels else [""] * n)
    ax.tick_params(axis="x", colors=GREY, labelsize=13 * k, length=0, pad=7)
    ax.tick_params(axis="y", length=0, pad=10)
    ax.grid(axis="x", color=LIGHT, lw=1); ax.set_axisbelow(True)
    for lab in ax.get_yticklabels():
        lab.set_fontproperties(font("sans", name_size * k))
        lab.set_color(BODY)
    for i, s in enumerate(d.itertuples()):
        ax.plot([s.stories_per_100_low, s.stories_per_100_high], [i, i], color=GREY,
                lw=1.6 * k, solid_capstyle="round", zorder=3)
        ax.scatter([s.stories_per_100_crashes], [i], s=70 * k, color=INK, edgecolor=BG, linewidth=1.5, zorder=4)
        ax.text(s.stories_per_100_high * 1.25, i, fmt(s.stories_per_100_crashes), va="center", ha="left",
                color=BODY, fontproperties=font("sans", val_size * k),
                path_effects=[pe.withStroke(linewidth=3, foreground=BG)], zorder=5)


NOTE = "Headlines include crashes nobody died in, so a make can have more than 100."


def by_make(fmt_, name, no_self_driving=False):
    sr = pd.read_csv(DATA / "second_reader.csv").iloc[0]
    read = int(sr.headlines_read_by_hand)
    D = R
    title = "News stories about crashes, per 100 fatal crashes, by car make, 2020\u20132024"
    extra = ""
    if no_self_driving:
        D = pd.read_csv(DATA / "coverage_ratio_no_self_driving.csv").sort_values(
            "stories_per_100_crashes", ascending=False).reset_index(drop=True)
        title = "News stories about crashes, per 100 fatal crashes, by car make, 2020\u20132024, without self-driving headlines"
        n_t = int(D.set_index("make").loc["Tesla", "stories_removed"])
        n_o = int(D.stories_removed.sum()) - n_t
        extra = (f"Leaves out {n_t} Tesla stories and {n_o} others whose headline mentions Autopilot, self-driving, "
                 f"driverless, autonomous or driver-assistance software.")
    rr = D.set_index("make")
    pairs = "; ".join(f"{m} {rr.loc[m, 'stories_adjusted']:,.0f}{NB}/{NB}{int(rr.loc[m, 'fars_crashes']):,}"
                      for m in ["Lamborghini", "Ferrari", "Tesla", "Chevrolet"])
    sub = (f"Stories naming the make, or one of its models, with a crash word in the headline, in Media Cloud\u2019s archive of US national and "
           f"local news, for every 100 fatal crashes involving that make\u2019s cars, SUVs, pickups and vans. "
           f"Lines show the 90%{NB}margin of error.")
    if extra and fmt_ != "blog":
        title = "Crash news stories per 100 fatal crashes, by car make, without self-driving headlines"
        sub = (f"US news stories naming the make or a model with a crash word in the headline, 2020\u20132024, for every "
               f"100 fatal crashes. Lines show the 90%{NB}margin of error.")
    pg = Page(fmt_, title,
              sub,
              (extra or NOTE) if fmt_ == "blog" else extra,
              ("" if fmt_ == "blog" and not extra else NOTE + " ") + f"Sources: Media Cloud, US National and State & Local collections; NHTSA Fatality Analysis Reporting System "
              f"(FARS), make from the vehicle ID number. Copies of a headline within 3 days count once; Cybertruck counts as "
              f"Tesla. Leaves out recalls, federal investigations, lawsuits not about one crash, business news and crashes "
              f"abroad. An AI model read {read:,} headlines one at a time; a person rechecked 100 and agreed on {int(sr.agreed)} of {int(sr.second_reader_decided)}. The rest are adjusted for the share found wrong. "
              + ("" if extra and fmt_ != "blog" else f"Stories / fatal crashes: {pairs}."),
              WATERMARK)
    k = pg.k
    top, bottom = 1 - pg.top / pg.H - 0.01, pg.bottom / pg.H + (0.065 if fmt_ == "blog" else 0.08)
    blog = fmt_ == "blog"
    name_fp, box_w = font("sans", (15 if blog else 12.5) * k), (1.0 if blog else 0.85)
    left = plot_left(MARGIN, box_w, name_fp, pg.W)
    ax = pg.fig.add_axes([left, bottom, 0.96 - left, top - bottom])
    dots(ax, k, D, [0.1, 1, 10, 100, 1000], labels=False, val_size=13 if blog else 12)
    label_column(pg.fig, ax, D.make, MARGIN, box_w, name_fp)
    ax.set_xlabel("Crash news stories per 100 fatal crashes (log scale)", color=GREY,
                  fontproperties=font("sans", 13.5 * k), labelpad=8)
    pg.save(OUT / name)


# Label offsets in points (dx, dy) from each dot, chosen by eye so names sit in clear space.
OFFSETS = {"Honda": (0, -13, "center"), "Hyundai": (0, -13, "center"), "Dodge": (-9, 6), "Volkswagen": (-9, 0), "Buick": (9, 5),
           "Chrysler": (-9, -4), "GMC": (0, -13, "center"), "Nissan": (9, -3), "Toyota": (9, 1), "Chevrolet": (9, 2),
           "Subaru": (-9, 0)}


RATE_LABEL_X = {1000: 120, 100: 40, 10: 3000, 1: 60000}   # fatal crashes where each line's label sits, in clear space


def rates(ax, k):
    """Faint diagonals where a make would sit at 1, 10, 100 or 1,000 stories per 100 fatal crashes, labeled on the line."""
    x0, x1 = ax.get_xlim(); y0, y1 = ax.get_ylim()
    for r, xl in RATE_LABEL_X.items():
        xs = np.array([x0, x1])
        ax.plot(xs, xs * r / 100, color=LIGHT, lw=1.3, ls=(0, (5, 4)), zorder=1)
        yl = xl * r / 100
        a, b = ax.transData.transform([(xl, yl), (xl * 2, yl * 2)])
        ax.text(xl, yl, f"{tick(r)} per 100", rotation=np.degrees(np.arctan2(b[1] - a[1], b[0] - a[0])),
                rotation_mode="anchor", ha="center", va="center", color=GREY, fontproperties=font("sans", 11.5 * k),
                path_effects=[pe.withStroke(linewidth=4, foreground=BG)], zorder=2)
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1)


def scatter(fmt_, name):
    """Crash stories against fatal crashes, one dot per make, both on log scales."""
    pg = Page(fmt_, "News stories about crashes and fatal crashes, by car make, 2020\u20132024",
              "Each dot is a make of car: fatal crashes involving its cars, SUVs, pickups and vans in the US (across), and "
              "stories naming the make or one of its models with a crash word in the headline, in Media Cloud\u2019s archive of US national "
              "and local news (up). Dashed lines mark 1, 10, 100 and 1,000 stories per 100 fatal crashes.",
              "",
              f"Sources: Media Cloud, US National and State & Local collections; NHTSA Fatality Analysis Reporting System "
              f"(FARS), make from the vehicle ID number. Both axes are on a log scale. Headlines include crashes nobody "
              f"died in. Copies of a headline within 3 days count once; Cybertruck counts as Tesla. Leaves out recalls, "
              f"federal investigations, lawsuits not about one crash, business news and crashes abroad. Story counts are "
              f"adjusted for headlines found on reading (by an AI model, rechecked in part by a person) not to be about a US crash. Model names that are also places or words "
              f"(Malibu, Pilot) count only at the share of real crashes found in checked samples.",
              WATERMARK)
    k = pg.k
    top, bottom = 1 - pg.top / pg.H - 0.015, pg.bottom / pg.H + (0.07 if fmt_ == "blog" else 0.085)
    ax = pg.fig.add_axes([0.18, bottom, 0.76, top - bottom])
    ax.set_facecolor(BG)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlim(5, 150000); ax.set_ylim(5, 2000)
    xt, yt = [10, 100, 1000, 10000], [10, 100, 1000]
    ax.xaxis.set_major_locator(FixedLocator(xt)); ax.xaxis.set_minor_locator(NullLocator())
    ax.yaxis.set_major_locator(FixedLocator(yt)); ax.yaxis.set_minor_locator(NullLocator())
    ax.set_xticklabels([f"{t:,}" for t in xt]); ax.set_yticklabels([f"{t:,}" for t in yt])
    ax.tick_params(colors=GREY, labelsize=13 * k, length=0, pad=7)
    ax.grid(color=LIGHT, lw=1); ax.set_axisbelow(True)
    ax.set_xlabel("Fatal crashes, 2020\u20132024 (each gridline is 10 times the last)", color=GREY, fontproperties=font("sans", 13.5 * k), labelpad=8)
    ax.set_ylabel("Crash news stories naming the make\n(each gridline is 10 times the last)", color=GREY, fontproperties=font("sans", 13.5 * k), labelpad=8)
    rates(ax, k)
    pg.fig.canvas.draw()
    bw, bh = (0.6, 0.2) if fmt_ == "blog" else (0.5, 0.17)
    for s in R.itertuples():
        ax.scatter([s.fars_crashes], [s.stories_adjusted], s=60 * k, color=INK, edgecolor=BG, linewidth=1.5, zorder=4)
        dx, dy, *ha = OFFSETS.get(s.make, (8, 0))
        ha = ha[0] if ha else "left" if dx >= 0 else "right"
        img = logo(s.make)
        if img is None:
            ax.annotate(s.make, (s.fars_crashes, s.stories_adjusted), xytext=(dx * k, dy * k), textcoords="offset points",
                        ha=ha, va="center", color=BODY, fontproperties=font("sans", 13 * k), zorder=5)
            continue
        h, w = img.shape[:2]
        z = min(bw * 72 / w, bh * 72 / h)
        align = {"left": 0, "right": 1, "center": 0.5}[ha]
        ax.add_artist(AnnotationBbox(OffsetImage(img, zoom=z, resample=True), (s.fars_crashes, s.stories_adjusted),
                                     xybox=(dx * k, dy * k), boxcoords="offset points", box_alignment=(align, 0.5),
                                     frameon=False, zorder=5))
    pg.save(OUT / name)


def tesla_self_driving(fmt_, name):
    """Tesla's rate with and without self-driving headlines, against the makes around it."""
    nsd = pd.read_csv(DATA / "coverage_ratio_no_self_driving.csv").set_index("make")
    t_all, t_no = R.set_index("make").loc["Tesla"], nsd.loc["Tesla"]
    rows = [("Lamborghini", "Lamborghini", r_("Lamborghini", "stories_per_100_crashes"), r_("Lamborghini", "stories_per_100_low"), r_("Lamborghini", "stories_per_100_high"), False),
            ("Ferrari", "Ferrari", r_("Ferrari", "stories_per_100_crashes"), r_("Ferrari", "stories_per_100_low"), r_("Ferrari", "stories_per_100_high"), False),
            ("Tesla", "Tesla, all headlines", t_all.stories_per_100_crashes, t_all.stories_per_100_low, t_all.stories_per_100_high, True),
            ("Tesla", "Tesla, without\nself-driving headlines" if fmt_ == "blog" else "Tesla, no self-driving",
             t_no.stories_per_100_crashes, t_no.stories_per_100_low, t_no.stories_per_100_high, True)]
    rows += [(m, m, r_(m, "stories_per_100_crashes"), r_(m, "stories_per_100_low"), r_(m, "stories_per_100_high"), False)
             for m in ["Porsche", "Jeep", "Kia", "Chevrolet", "Ford"]]
    n_sd, n_all = int(t_no.stories_removed), int(t_all.stories)
    drop = 1 - t_no.stories_per_100_crashes / t_all.stories_per_100_crashes
    pg = Page(fmt_, "News stories about Tesla crashes per 100 fatal crashes, with and without self-driving headlines, 2020\u20132024",
              f"Stories naming the make, or one of its models, with a crash word in the headline, in Media Cloud\u2019s archive "
              f"of US national and local news, for every 100 fatal crashes involving that make\u2019s cars, SUVs, pickups and vans. "
              f"Lines show the 90%{NB}margin of error.",
              f"About 1 in 4 of Tesla\u2019s crash stories mention Autopilot, self-driving, driverless, autonomous or "
              f"driver-assistance software. Without them, Tesla\u2019s rate falls {drop:.0%}.",
              f"Sources: Media Cloud, US National and State & Local collections; NHTSA Fatality Analysis Reporting System "
              f"(FARS), make from the vehicle ID number. Headlines include crashes nobody died in. Copies of a headline within "
              f"3 days count once; Cybertruck counts as Tesla. Leaves out recalls, federal investigations (including of "
              f"Autopilot), lawsuits not about one crash, business news and crashes abroad. Tesla: {t_all.stories_adjusted:,.0f} "
              f"stories in all, {t_no.stories_adjusted:,.0f} without self-driving headlines; {int(t_all.fars_crashes)} fatal crashes.",
              WATERMARK)
    k = pg.k
    blog = fmt_ == "blog"
    top, bottom = 1 - pg.top / pg.H - 0.01, pg.bottom / pg.H + (0.065 if blog else 0.08)
    name_fp, box_w = font("sans", (15 if blog else 12.5) * k), (1.0 if blog else 0.85)
    labels = [r[1] for r in rows]
    left = (MARGIN + box_w + 0.12 + max(text_width(l.split("\n")[0], name_fp) for l in labels) + 0.2) / pg.W
    ax = pg.fig.add_axes([left, bottom, 0.93 - left, top - bottom])
    ax.set_facecolor(BG)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ticks = [0.1, 1, 10, 100, 1000]
    ax.set_xscale("log"); ax.set_xlim(0.3, 4500); ax.set_ylim(len(rows) - 0.4, -0.6)
    ax.xaxis.set_major_locator(FixedLocator(ticks[1:])); ax.xaxis.set_minor_locator(NullLocator())
    ax.set_xticklabels([tick(t) for t in ticks[1:]])
    ax.set_yticks([])
    ax.tick_params(axis="x", colors=GREY, labelsize=13 * k, length=0, pad=7)
    ax.grid(axis="x", color=LIGHT, lw=1); ax.set_axisbelow(True)
    for i, (m, lab, v, lo, hi, hot) in enumerate(rows):
        c = COPPER if hot else INK
        ax.plot([lo, hi], [i, i], color=COPPER if hot else GREY, lw=(2.4 if hot else 1.6) * k, solid_capstyle="round", zorder=3)
        ax.scatter([v], [i], s=(110 if hot else 70) * k, color=c, edgecolor=BG, linewidth=1.5, zorder=4)
        ax.text(hi * 1.25, i, fmt(v), va="center", ha="left", color=INK if hot else BODY,
                fontproperties=font("sans", (15 if hot else 13) * k * (1 if blog else 0.95)),
                path_effects=[pe.withStroke(linewidth=3, foreground=BG)], zorder=5)
    ax.annotate("", (t_no.stories_per_100_crashes, 3), xytext=(t_all.stories_per_100_crashes, 2),
                arrowprops=dict(arrowstyle="-|>", color=COPPER, lw=1.4 * k, shrinkA=6, shrinkB=6), zorder=2)
    label_column(pg.fig, ax, [r[0] for r in rows], MARGIN, box_w, name_fp, labels=labels,
                 colors=[INK if r[5] else BODY for r in rows], max_h=0.3 if blog else 0.24)
    ax.set_xlabel("Crash news stories per 100 fatal crashes (log scale)", color=GREY,
                  fontproperties=font("sans", 13.5 * k), labelpad=8)
    pg.save(OUT / name)


def og_image(name):
    """Link preview: the post's opening comparison. The homepage card crops to roughly the middle half of the
    height, so the comparison sits there; the title line and sources at the edges may be cut."""
    W, H = 8, 4.2
    fig = plt.figure(figsize=(W, H), dpi=DPI, facecolor=BG)
    fig.text(0.05, 0.9, "US fatal crashes and crash headlines, 2020\u20132024", fontproperties=font("serif", 19),
             color=INK, va="center")
    cols = {"fars_crashes": (0.6, "Fatal crashes"), "stories_adjusted": (0.86, "Crash headlines,\nfatal or not")}
    for col, (x, head) in cols.items():
        fig.text(x, 0.7, head, fontproperties=font("sans", 13), color=GREY, ha="center", va="center", linespacing=1.25)
    for y, make in [(0.53, "Chevrolet"), (0.33, "Ferrari")]:
        fig.add_artist(plt.Line2D([0.05, 0.95], [y - 0.1, y - 0.1], color=LIGHT, lw=1)) if make == "Chevrolet" else None
        img = logo(make)
        if img is not None:
            h, w = img.shape[:2]
            fig.add_artist(AnnotationBbox(OffsetImage(img, zoom=min(1.9 * 72 / w, 0.62 * 72 / h), resample=True),
                                          (0.2, y), xycoords="figure fraction", frameon=False))
        else:
            fig.text(0.2, y, make, fontproperties=font("sans", 22), color=INK, ha="center", va="center")
        for col, (x, _) in cols.items():
            fig.text(x, y, f"{r_(make, col):,.0f}", fontproperties=font("serif", 40), color=INK, ha="center", va="center")
    fig.text(0.05, 0.07, "Sources: NHTSA FARS; Media Cloud US national and local news", fontproperties=font("sans", 10),
             color=GREY, va="bottom")
    fig.text(0.95, 0.07, WATERMARK, fontproperties=font("sans", 11), color=GREY, va="bottom", ha="right")
    fig.savefig(OUT / name, facecolor=BG)
    plt.close(fig)


CHARTS = [("crash-stories-by-make", by_make), ("stories-vs-crashes", scatter),
          ("tesla-self-driving", tesla_self_driving)]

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
