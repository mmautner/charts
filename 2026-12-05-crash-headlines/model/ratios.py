"""Crash stories per 100 fatal crashes, and the coverage ratio, by make, 2020-2024.

usage (from the post folder): python -I model/ratios.py raw data
Reads raw/mediacloud/classified.csv (model/classify.py), raw/validation/verdicts.csv and data/validation.csv
(model/validate.py), and data/fars_makes.csv (model/fars_makes.py). Writes:
  data/coverage_ratio.csv              make: stories, articles, FARS crashes, stories and articles per 100 fatal
                                       crashes, and the coverage ratio, each with a 90% interval
  data/coverage_ratio_tesla_year.csv   Tesla by year, same method within each year
  data/coverage_sensitivity.csv        stories per 100 fatal crashes under alternative choices
  data/coverage_ratio_no_self_driving.csv  the same, leaving out stories whose headline mentions Autopilot,
                                       self-driving, driverless, autonomous or driver-assistance software

Stories are deduplicated headlines (model/classify.py) tagged `crash` that name the make, or one of its models without
the make (inputs/mediacloud_fetch.py, model/bare.py). Cybertruck headlines count toward Tesla.
Stories per 100 fatal crashes = 100 x stories naming the make / the make's fatal crashes in FARS (cars, SUVs, pickups,
vans). Headlines include nonfatal crashes, so this is a rate of coverage, not a share of fatal crashes covered.
Coverage ratio = (make's share of crash stories among the 19 makes) / (its share of their FARS fatal crashes).

False positives: a story that was read (README: Second reader) counts 1 if it was a US road crash involving that make, 0 if not. A
story nobody read counts by where it came from:
  make name          1 - the make's false-positive rate in the round-3 sample if that rate is above 10%, else 1
  model name         the share real in the round-4 sample for that make and kind of model match (distinctive name,
                     ambiguous name next to a vehicle word); makes with no sample use the share across all makes
  bare model name    the share real in the round-4 sample for that make's group (model/bare.py); the "other" group,
                     with no vehicle cue, uses the share across all makes' samples

90% intervals: 2,000 bootstrap draws that resample calendar weeks of news (all makes together, so a week with a burst
of follow-ups moves as one), redraw each adjusted make's rate and each model group's share real from Beta(k + 0.5, n - k + 0.5), and redraw every
make's FARS crash count from a Poisson distribution with the observed count as its mean (a make with 10 fatal crashes
in five years could as easily have had 6 or 15).
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bare import stratum  # noqa: E402

RAW, DATA = Path(sys.argv[1]), Path(sys.argv[2])
MAKES = ["chevrolet", "ford", "toyota", "honda", "nissan", "dodge", "jeep", "gmc", "hyundai", "kia", "ram",
         "chrysler", "subaru", "buick", "volkswagen", "tesla", "porsche", "lamborghini", "ferrari"]
FARS_NAME = {"chevrolet": "Chevrolet", "ford": "Ford", "toyota": "Toyota", "honda": "Honda", "nissan": "Nissan",
             "dodge": "Dodge", "jeep": "Jeep", "gmc": "GMC", "hyundai": "Hyundai", "kia": "Kia", "ram": "Ram",
             "chrysler": "Chrysler", "subaru": "Subaru", "buick": "Buick", "volkswagen": "Volkswagen",
             "tesla": "Tesla", "porsche": "Porsche", "lamborghini": "Lamborghini", "ferrari": "Ferrari"}
B, SEED, THRESHOLD = 2000, 20261205, 0.10
# Headlines about driver-assistance or self-driving software, for the version without them.
SELF_DRIVING = (r"autopilot|self-driving|self driving|full self|\bfsd\b|driverless|autonomous|driver.?assist"
                r"|no one in the driver|nobody in the driver")

d = pd.read_csv(RAW / "mediacloud" / "classified.csv", parse_dates=["date"])
bare = pd.read_csv(RAW / "mediacloud" / "classified_bare.csv", parse_dates=["date"])
bare["source"] = ["bare:" + stratum(m, t) for m, t in zip(bare.make, bare.title)]
d = pd.concat([d, bare], ignore_index=True)
d["make"] = d.make.replace({"cybertruck": "tesla"})
d["story"] = d.story.str.replace("^cybertruck:", "tesla:", regex=True)
d = d[d.make.isin(MAKES)].drop_duplicates(["make", "url"])   # same article from the Tesla and Cybertruck queries
d["week"] = d.date.dt.to_period("W").astype(str)
ver = pd.read_csv(RAW / "validation" / "verdicts.csv")
ver = ver.assign(ok=(ver.verdict == "crash").astype(float)).groupby(["url", "make"]).ok.mean()
val = pd.read_csv(DATA / "validation.csv").set_index("make")
vm = pd.read_csv(DATA / "validation_models.csv")
VM = {(r.make, r.source): (r.real, r.sample) for r in vm.itertuples()}
POOLED = {src: (g.real.sum(), g["sample"].sum()) for src, g in vm[~vm.source.str.startswith("bare")].groupby("source")}


OTHER = tuple(vm[vm.source == "bare:other"][["real", "sample"]].sum())


def group_counts(make, source):
    """(real, sample) behind the share used for a make's unread model-name stories. Bare headlines with no vehicle cue
    ("other") are pooled across makes: no make's sample of them held a real crash, and a sample of 30 alone leaves
    too wide a range for pools of thousands."""
    if source == "bare:other":
        return OTHER
    return VM.get((make, source)) or POOLED.get(source, (0, 1))
fars = pd.read_csv(DATA / "fars_makes.csv")


def story_table(tags=("crash",)):
    """One row per story: make, week, year, articles, and `read` = share of its read headlines judged right (NaN if
    nobody read it). Only `crash` stories were read; stories with other tags count 1."""
    k = d[d.tag.isin(tags)].copy()
    k["ok"] = [ver.get((u, m), np.nan) for u, m in zip(k.url, k.make)]
    order = {"make": 0, "distinct": 1, "phrase": 2}
    st = k.groupby(["make", "story"]).agg(week=("week", "min"), year=("date", lambda x: x.min().year),
                                          articles=("url", "size"), read=("ok", "mean"), tag=("tag", "first"),
                                          source=("source", lambda x: min(x, key=lambda v: order.get(v, 3))),
                                          self_driving=("title", lambda x: x.str.contains(SELF_DRIVING, case=False).any()))
    st.loc[(st.tag != "crash") & (st.source == "make"), "read"] = 1.0   # model-name stories keep their sampled share
    return st.reset_index()


def rate(m):
    return val.loc[m, "sample_rate"] if m in val.index and val.loc[m, "sample_rate"] > THRESHOLD else 0.0


def shares(draw=None):
    """Share real for unread model-name stories, by (make, source): the sample share, or a Beta draw from it."""
    out = {}
    for m in MAKES:
        for src in set(d.source):
            if src == "make":
                continue
            k, n = group_counts(m, src)
            out[(m, src)] = draw.beta(k + .5, n - k + .5) if draw is not None else k / n
    return out


def weights(st, rates, sh):
    """Each story's weight: its verdict if read; if not, 1 - the make's rate for make-name stories, or the share real
    for model-name stories."""
    key = pd.MultiIndex.from_arrays([st.make, st.source])
    unread = pd.Series(sh).reindex(key).to_numpy(dtype=float, copy=True)
    make = (st.source == "make").to_numpy()
    unread[make] = 1 - st.make[make].map(rates).to_numpy()
    return st.read.fillna(pd.Series(unread, index=st.index))


def measures(st, crashes, rates, sh=None, col=None):
    w = weights(st, rates, sh or SHARES) * (st[col] if col else 1)
    s = w.groupby(st.make).sum().reindex(MAKES, fill_value=0)
    return 100 * s / crashes, (s / s.sum()) / (crashes / crashes.sum()), s


def bootstrap(st, crashes, rng):
    """Resample calendar weeks with replacement, redraw false-positive rates and shares real, and redraw FARS counts.
    Works on per-week totals: a make's stories in a draw are the read stories' verdicts plus each unread group's count
    times its drawn weight, summed over the drawn weeks."""
    weeks = pd.Index(sorted(st.week.unique()))
    wi = weeks.get_indexer(st.week)
    mi = pd.Index(MAKES).get_indexer(st.make)
    read = st.read.notna().to_numpy()
    R = np.zeros((len(weeks), len(MAKES)))
    np.add.at(R, (wi[read], mi[read]), st.read.to_numpy()[read])
    groups = pd.MultiIndex.from_arrays([st.make[~read], st.source[~read]]).unique()
    gi = groups.get_indexer(pd.MultiIndex.from_arrays([st.make[~read], st.source[~read]]))
    U = np.zeros((len(weeks), len(groups)))
    np.add.at(U, (wi[~read], gi), 1)
    gm = pd.Index(MAKES).get_indexer(groups.get_level_values(0))
    per, rat = [], []
    for _ in range(B):
        c = np.bincount(rng.integers(0, len(weeks), len(weeks)), minlength=len(weeks))
        fp = {m: rng.beta(val.loc[m, "sample_false_positives"] + .5,
                          val.loc[m, "sample"] - val.loc[m, "sample_false_positives"] + .5) if rate(m) > 0 else 0.0
              for m in MAKES}
        w = np.array([1 - fp[m] if src == "make" else rng.beta(*(lambda k, n: (k + .5, n - k + .5))(*group_counts(m, src)))
                      for m, src in groups])
        s = c @ R + np.bincount(gm, weights=(c @ U) * w, minlength=len(MAKES))
        cb = np.maximum(rng.poisson(crashes.values), 1)
        per.append(100 * s / cb), rat.append((s / s.sum()) / (cb / cb.sum()))
    return pd.DataFrame(per, columns=MAKES), pd.DataFrame(rat, columns=MAKES)


def crashes_for(year):
    f = fars[fars.year.astype(str) == str(year)].set_index("make").crashes
    return pd.Series({m: f.get(FARS_NAME[m], 0) for m in MAKES})


rng = np.random.default_rng(SEED)
SHARES = shares()
st = story_table()
rates = pd.Series({m: rate(m) for m in MAKES})
crashes = crashes_for("all")
per, r, s = measures(st, crashes, rates)
per_a, _, a = measures(st, crashes, rates, col="articles")
bp, br = bootstrap(st, crashes, rng)
res = pd.DataFrame({
    "make": [FARS_NAME[m] for m in MAKES],
    "stories": st.groupby("make").size().reindex(MAKES, fill_value=0).values,
    "stories_read": st.read.notna().groupby(st.make).sum().reindex(MAKES, fill_value=0).values,
    "stories_make_name": (st.source == "make").groupby(st.make).sum().reindex(MAKES, fill_value=0).values,
    "stories_model_name": st.source.isin(["distinct", "phrase"]).groupby(st.make).sum().reindex(MAKES, fill_value=0).values,
    "stories_bare_model_name": st.source.str.startswith("bare").groupby(st.make).sum().reindex(MAKES, fill_value=0).values,
    "unread_false_positive_rate": rates.values,
    "stories_adjusted": s.round(1).values,
    "articles": st.groupby("make").articles.sum().reindex(MAKES, fill_value=0).values,
    "articles_adjusted": a.round(1).values,
    "fars_crashes": crashes.values,
    "stories_per_100_crashes": per.round(3).values,
    "stories_per_100_low": bp.quantile(.05).round(3).values,
    "stories_per_100_high": bp.quantile(.95).round(3).values,
    "articles_per_100_crashes": per_a.round(3).values,
    "story_share": (s / s.sum()).round(5).values,
    "crash_share": (crashes / crashes.sum()).round(5).values,
    "ratio": r.round(3).values,
    "ratio_low": br.quantile(.05).round(3).values,
    "ratio_high": br.quantile(.95).round(3).values,
}).sort_values("stories_per_100_crashes", ascending=False)
res.to_csv(DATA / "coverage_ratio.csv", index=False)
print(res.drop(columns=["story_share", "crash_share"]).to_string(index=False))

# The same measure without any story whose headline mentions driver-assistance or self-driving software.
sn = st[~st.self_driving]
pn, rn, s_n = measures(sn, crashes, rates)
bpn, _ = bootstrap(sn, crashes, rng)
nsd = pd.DataFrame({
    "make": [FARS_NAME[m] for m in MAKES],
    "stories_removed": st.self_driving.groupby(st.make).sum().reindex(MAKES, fill_value=0).values,
    "stories_adjusted": s_n.round(1).values, "fars_crashes": crashes.values,
    "stories_per_100_crashes": pn.round(3).values,
    "stories_per_100_low": bpn.quantile(.05).round(3).values, "stories_per_100_high": bpn.quantile(.95).round(3).values,
}).sort_values("stories_per_100_crashes", ascending=False)
nsd.to_csv(DATA / "coverage_ratio_no_self_driving.csv", index=False)
print(nsd[nsd.stories_removed > 0].to_string(index=False))

# Tesla by year: that year's stories and that year's FARS crashes.
rows = []
for y in range(2020, 2025):
    sy, cy = st[st.year == y], crashes_for(y)
    py, ry, syy = measures(sy, cy, rates)
    bpy, bry = bootstrap(sy, cy, rng)
    rows.append({"year": y, "tesla_stories": int((sy.make == "tesla").sum()), "tesla_stories_adjusted": round(syy["tesla"], 1),
                 "tesla_fars_crashes": int(cy["tesla"]),
                 "stories_per_100_crashes": round(py["tesla"], 2), "stories_per_100_low": round(bpy["tesla"].quantile(.05), 2),
                 "stories_per_100_high": round(bpy["tesla"].quantile(.95), 2),
                 "other_makes_stories_per_100_crashes": round(100 * syy.drop("tesla").sum() / cy.drop("tesla").sum(), 3),
                 "ratio": round(ry["tesla"], 2), "ratio_low": round(bry["tesla"].quantile(.05), 2),
                 "ratio_high": round(bry["tesla"].quantile(.95), 2)})
ty = pd.DataFrame(rows)
ty.to_csv(DATA / "coverage_ratio_tesla_year.csv", index=False)
print(ty.to_string(index=False))

# Sensitivity: stories per 100 fatal crashes under alternative choices (point estimates).
no_adj = st.assign(read=1.0)
alt = {"main": per,
       "make names only (no model-name headlines)": measures(st[st.source == "make"], crashes, rates)[0],
       "model names: distinctive only, no ambiguous names": measures(
           st[st.source.isin(["make", "distinct"])], crashes, rates)[0],
       "no false-positive adjustment for make names": measures(
           no_adj[no_adj.source == "make"].pipe(lambda x: pd.concat([x, st[st.source != "make"]])),
           crashes, pd.Series(0.0, index=MAKES))[0],
       "adjust every make with unread stories": measures(
           st, crashes, val.sample_rate.reindex(MAKES).fillna(0))[0],
       "count federal-investigation headlines": measures(story_table(("crash", "investigation")), crashes, rates)[0],
       "count lawsuit/business and many-crash headlines too": measures(
           story_table(("crash", "investigation", "business", "many_crashes")), crashes, rates)[0],
       "raw articles instead of stories": per_a}
top_week = st.groupby(["make", "week"]).size().reset_index().sort_values(0).groupby("make").tail(1)
drop = st.merge(top_week[["make", "week"]], how="left", indicator=True)
alt["without each make's busiest week"] = measures(drop[drop._merge == "left_only"].drop(columns="_merge"),
                                                   crashes, rates)[0]
sens = pd.DataFrame(alt).round(3)
sens.index = [FARS_NAME[m] for m in sens.index]
sens.to_csv(DATA / "coverage_sensitivity.csv", index_label="make")
print(sens.sort_values("main", ascending=False).to_string())
