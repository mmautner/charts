"""Tag each make's crash headlines, and collapse syndicated copies into stories.

usage (from the post folder): python -I model/classify.py raw/mediacloud data
Reads raw/mediacloud/<make>.jsonl, <make>_distinct.jsonl and <make>_phrase.jsonl (inputs/mediacloud_fetch.py): headlines
naming the make, a distinctive model, or an ambiguous model next to a vehicle word. Copies across the three are merged
into one story. <make>_bare.jsonl (ambiguous model names alone) goes to raw/mediacloud/classified_bare.csv for sampling.
Writes:
  raw/mediacloud/classified.csv    one row per article: make, date, outlet, title, tag, story id (not committed:
                                   headlines are third-party text)
  data/headlines_by_make.csv       make x year x tag: articles and deduped stories (counts only)

Tags, checked in this order (first match wins; the make-specific not_the_make rules run first):
  roundup          news roundups and reader letters that list unrelated items
  not_the_make     the word isn't the car brand: a person, place, newspaper, verb, arena (Whitey Ford, Dodge County,
                   "tried to ram police", Chevy Chase, The VW Independent, Kia Forum)
  motor_racing     Formula 1, NASCAR, and other racing
  not_road         films, toys, plant, factory and workplace deaths, plane crashes, storms
  recall           recalls and airbag-defect deaths
  crash_test       crash tests and safety ratings (IIHS)
  investigation    federal investigations (NHTSA, NTSB, "US probes", "feds")
  business         dealerships and founders, stock, earnings, sales, executives, and lawsuits that name no single crash (a lawsuit over
                   one crash counts as a crash story, as do jury verdicts and settlements over one crash)
  product          a model or feature "is dead", discontinued, "killed off"
  many_crashes     reports that count or summarize many crashes ("involved in 70% of...", "hundreds of crashes")
  not_a_crash      a shooting or other death with no crash or collision word
  abroad           names a place outside the US (FARS covers US crashes only)
  crash            kept: a specific crash, collision, or person struck
Only `crash` counts toward the coverage ratio; the other tags are reported so the size of each bucket is visible.
"""
import json
import sys
import datetime as dt
from pathlib import Path

import pandas as pd

RAW, DATA = Path(sys.argv[1]), Path(sys.argv[2])
MAKES = ["chevrolet", "ford", "toyota", "honda", "nissan", "dodge", "jeep", "gmc", "hyundai", "kia", "ram",
         "chrysler", "subaru", "buick", "volkswagen", "tesla", "cybertruck", "porsche", "lamborghini", "ferrari"]
NAME = {"chevrolet": r"chevrolet|chevy", "volkswagen": r"volkswagen|vw", "tesla": r"tesla|cybertruck"}

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rules import tag, norm  # noqa: E402


def stories(df):
    """Union articles of one make whose normalized headlines are near-identical (Jaccard >= 0.6, or one's words are
    90% inside the other's) and published within 3 days of each other. Returns a story id per row."""
    df = df.sort_values("date")
    toks, dates = list(df.words), list(df.date)
    parent = list(range(len(df)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for i in range(len(df)):
        j = i - 1
        while j >= 0 and (dates[i] - dates[j]).days <= 3:
            a, b = toks[i], toks[j]
            if a and b:
                inter = len(a & b)
                if inter / len(a | b) >= 0.6 or inter / min(len(a), len(b)) >= 0.9:
                    parent[find(i)] = find(j)
            j -= 1
    return pd.Series([find(i) for i in range(len(df))], index=df.index)


SOURCES = {"make": "{m}", "distinct": "{m}_distinct", "phrase": "{m}_phrase", "bare": "{m}_bare"}
rows = []
for m in MAKES:
    for src, f in SOURCES.items():
        path = RAW / (f.format(m=m) + ".jsonl")
        if not path.exists():
            continue
        for line in open(path):
            s = json.loads(line)
            if s["publish_date"] in (None, "None"):
                continue
            rows.append({"make": m, "source": src, "date": dt.date.fromisoformat(s["publish_date"]),
                         "outlet": s["media_name"], "url": s["url"], "title": s["title"] or ""})
df = pd.DataFrame(rows)
df = df[(df.date >= dt.date(2020, 1, 1)) & (df.date <= dt.date(2024, 12, 31))]
# Make headlines get the make's own not-the-make rules; model headlines get the model rules (model_<make>).
df["tag"] = [tag(m if src == "make" else f"model_{m}", t) for m, src, t in zip(df.make, df.source, df.title)]
# Bare ambiguous-model headlines are kept apart: they are only sampled, to estimate how many are real.
bare = df[df.source == "bare"].copy()
df = df[df.source != "bare"]
df["words"] = df.title.map(norm)
df["story"] = -1
for (m, tg), g in df.groupby(["make", "tag"]):
    df.loc[g.index, "story"] = stories(g)
df["story"] = df.make + ":" + df.tag + ":" + df.story.astype(str)
df["year"] = pd.to_datetime(df.date).dt.year
df.drop(columns="words").to_csv(RAW / "classified.csv", index=False)
bare["words"] = bare.title.map(norm)
bare["story"] = -1
for (m, tg), g in bare.groupby(["make", "tag"]):
    bare.loc[g.index, "story"] = stories(g)
bare["story"] = bare.make + ":bare:" + bare.tag + ":" + bare.story.astype(str)
bare.drop(columns="words").to_csv(RAW / "classified_bare.csv", index=False)

out = df.groupby(["make", "year", "tag"]).agg(articles=("title", "size"), stories=("story", "nunique")).reset_index()
tot = df.groupby(["make", "tag"]).agg(articles=("title", "size"), stories=("story", "nunique")).reset_index().assign(year="all")
out = pd.concat([out, tot])
out.to_csv(DATA / "headlines_by_make.csv", index=False)

w = tot.pivot(index="make", columns="tag", values="articles").fillna(0).astype(int)
w["kept_stories"] = tot[tot.tag == "crash"].set_index("make").stories
print(w.loc[MAKES].to_string())
