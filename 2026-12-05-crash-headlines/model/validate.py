"""Hand-checked verdicts on counted crash stories, and each make's false-positive rate.

usage (from the post folder): python -I model/validate.py raw data
Reads raw/mediacloud/classified.csv (model/classify.py) and the checked samples in raw/validation/ (one
headline per story; verdict filled in one headline at a time, by an AI model, with 100 rechecked by a person: crash,
false_positive, or abroad). Not committed: they hold headlines.

A headline is a false positive if it isn't about one road crash, collision, or person struck that involved a vehicle
of that make, or if the crash was outside the US (FARS covers the US only).

Rounds 1 and 2 were drawn while the rules in model/rules.py were being written, and the rules were fixed using them,
so their rates are optimistic. Round 3 was drawn after the rules were frozen, from stories no earlier round touched,
and gives the clean rate. Each headline is re-tagged with the final rules; only those still tagged `crash` count.

Between them, rounds 1-3 read every counted story for 13 of the 19 makes. model/ratios.py uses the verdicts directly
(stories read and found wrong are dropped, stories read and found right are kept) and applies a rate only to stories
nobody read, using round 3.

Round 4 (validation_sample_4_models.csv, validation_sample_4_bare.csv) checks headlines that name a model without the
make: distinctive model names, ambiguous names next to a vehicle word, and bare ambiguous names by group (model/bare.py).

Writes:
  data/validation_models.csv    per make and source: sample, real crashes, share real, 90% Wilson interval
  raw/validation/verdicts.csv   url, make, round, verdict (for model/ratios.py)
  data/validation.csv           per make: counted stories, stories read, false positives found, stories not read,
                                and the round-3 sample size, false positives, rate, and 90% Wilson interval
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rules import tag  # noqa: E402
from bare import stratum  # noqa: E402

RAW, DATA = Path(sys.argv[1]), Path(sys.argv[2])
s = pd.concat([pd.read_csv(RAW / "validation" / f"validation_sample{x}.csv").assign(round=r)
               for r, x in ((1, ""), (2, "_2"), (3, "_3"))], ignore_index=True)
# A second reader (Max) reviewed 100 of these headlines blind (raw/validation/review_final.csv: both readers'
# verdicts and the final one after talking through each disagreement). The final verdict replaces the first reading.
FINAL = pd.read_csv(RAW / "validation" / "review_final.csv")
OVERRIDE = {(u, mk): ("crash" if f == "crash" else "false_positive") for u, mk, f in zip(FINAL.url, FINAL.make, FINAL.final)}


def reconcile(df):
    key = list(zip(df.url, df.make.replace({"cybertruck": "tesla"})))
    df["verdict"] = [OVERRIDE.get(k, v) for k, v in zip(key, df.verdict)]
    return df


s = reconcile(s)
s["tag_now"] = [tag(m, t) for m, t in zip(s.make, s.title)]
s["make"] = s.make.replace({"cybertruck": "tesla"})
kept = s[s.tag_now == "crash"].copy()
kept["fp"] = kept.verdict.isin(["false_positive", "abroad"])

c = pd.read_csv(RAW / "mediacloud" / "classified.csv")
c["make"] = c.make.replace({"cybertruck": "tesla"})
c["story"] = c.story.str.replace("^cybertruck:", "tesla:", regex=True)
c = c[c.tag == "crash"].drop_duplicates(["make", "url"])
c = c[c.groupby(["make", "story"]).source.transform(lambda x: (x == "make").any())]
c = c.merge(kept[["url", "make", "fp"]], on=["url", "make"], how="left")
per_story = c.groupby(["make", "story"]).fp.agg(lambda x: x.dropna().mean() if x.notna().any() else np.nan)

z = 1.645
r3 = kept[kept["round"] == 3].groupby("make").fp.agg(sample=("size"), sample_false_positives=("sum"))
v = pd.DataFrame({
    "stories": per_story.groupby("make").size(),
    "stories_read": per_story.notna().groupby("make").sum(),
    "false_positives_found": (per_story >= 0.5).groupby("make").sum(),
}).join(r3).fillna(0).astype(int)
v["stories_not_read"] = v.stories - v.stories_read
p, n = v.sample_false_positives / v["sample"].where(v["sample"] > 0), v["sample"]
mid = (p + z**2 / (2 * n)) / (1 + z**2 / n)
half = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / (1 + z**2 / n)
v["sample_rate"], v["sample_rate_low"], v["sample_rate_high"] = (
    p.round(3), (mid - half).clip(0).round(3), (mid + half).clip(upper=1).round(3))
v.reset_index().to_csv(DATA / "validation.csv", index=False)

print(f"{len(s)} reviewed over 3 rounds; {len(s) - len(kept)} now excluded by the final rules; {len(kept)} still counted")
print(v.to_string())
print("\n10 random round-3 headlines:")
for _, r in kept[kept["round"] == 3].sample(10, random_state=3).iterrows():
    print(f"  {r.make:11} {r.verdict:15} {r.title[:110]}")


# Round 4: headlines that name a model without the make, drawn after the model searches were set (model/bare.py,
# inputs/mediacloud_fetch.py). A verdict of crash means a US road crash involving a vehicle of that make.
def wilson(k, n):
    p = k / n
    mid = (p + z**2 / (2 * n)) / (1 + z**2 / n)
    half = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / (1 + z**2 / n)
    return round(p, 3), round(max(0, mid - half), 3), round(min(1, mid + half), 3)


m4 = reconcile(pd.read_csv(RAW / "validation" / "validation_sample_4_models.csv").assign(round=4))
b4 = reconcile(pd.read_csv(RAW / "validation" / "validation_sample_4_bare.csv").assign(round=4))
b4["source"] = ["bare:" + stratum(mk, t) for mk, t in zip(b4.make, b4.title)]
r4 = pd.concat([m4[["make", "source", "title", "url", "verdict", "round"]],
                b4[["make", "source", "title", "url", "verdict", "round"]]], ignore_index=True)
rows = []
for (mk, src), g in r4.groupby(["make", "source"]):
    k = int((g.verdict == "crash").sum())
    share, lo, hi = wilson(k, len(g))
    rows.append({"make": mk, "source": src, "sample": len(g), "real": k, "share_real": share,
                 "share_low": lo, "share_high": hi})
pd.DataFrame(rows).to_csv(DATA / "validation_models.csv", index=False)
print("\nmodel-name headlines, share real in checked samples:")
print(pd.DataFrame(rows).to_string(index=False))

pd.concat([kept[["url", "make", "round", "verdict"]], r4[["url", "make", "round", "verdict"]]]).to_csv(
    RAW / "validation" / "verdicts.csv", index=False)

agree = (FINAL["max"] == FINAL.mine).sum()
decided = FINAL["max"].isin(["crash", "not"]).sum()
n_read = len(pd.concat([kept[["url", "make"]], r4[["url", "make"]]]).drop_duplicates())
pd.DataFrame([{"headlines_read_by_hand": n_read, "headlines": len(FINAL), "second_reader_decided": decided, "agreed": agree,
               "first_reader_changed": int((FINAL.final != FINAL.mine).sum())}]).to_csv(DATA / "second_reader.csv", index=False)
print(f"second reader: agreed on {agree} of {decided} decided; first reading changed on {(FINAL.final != FINAL.mine).sum()}")
