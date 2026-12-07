"""Fetch crash headlines from Media Cloud (US national + US state & local collections), 2020-2024.

usage (from the post folder): python inputs/mediacloud_fetch.py [--counts-only] [QUERY_NAME ...]
Needs MEDIACLOUD_API_KEY in ../.env or .env or the environment. Writes raw/mediacloud/<name>.jsonl (not committed:
one line per article with id, date, outlet, url, title) and raw/mediacloud/counts.csv (raw article counts per
query and day, as Media Cloud reports them). `article_title` is Media Cloud's headline field (`title:` matches nothing).
Calls are spaced PAUSE seconds apart: some endpoints allow 2 calls a minute.

A call that times out (the server took over 60 s to answer) is retried after RETRY_WAIT seconds, up to RETRIES
times, and each retry is printed. Any other error (rate limit, auth, server) stops the script at once, with no retry
and no switch to another source.
Re-running resumes: finished queries are skipped, a partial one restarts from its saved pagination token.
"""
import csv
import datetime as dt
import json
import os
import sys
import time
from pathlib import Path

import mediacloud.api

START, END = dt.date(2020, 1, 1), dt.date(2024, 12, 31)
# Checked against their names below before any query runs.
COLLECTIONS = {34412234: "United States - National", 38379429: "United States - State & Local"}
RAW = Path("raw/mediacloud")
PAUSE = 31  # seconds between calls
_last = [0.0]


def wait():
    time.sleep(max(0, _last[0] + PAUSE - time.time()))
    _last[0] = time.time()

CRASH = ("crash OR crashes OR crashed OR collision OR collisions OR killed OR kills OR dies OR died OR dead "
         "OR fatal OR fatally OR struck OR wreck OR wrecks OR wrecked")

# Headline terms per make. Short forms readers see in headlines are included (Chevy, VW, Harley);
# Cybertruck counts toward Tesla and is also fetched on its own.
MAKES = {
    "ford": "Ford", "chevrolet": "Chevrolet OR Chevy", "toyota": "Toyota", "honda": "Honda",
    "nissan": "Nissan", "dodge": "Dodge", "harley": "Harley OR \"Harley-Davidson\"", "gmc": "GMC",
    "jeep": "Jeep", "hyundai": "Hyundai", "freightliner": "Freightliner", "kia": "Kia", "ram": "Ram",
    "yamaha": "Yamaha", "suzuki": "Suzuki",
    "tesla": "Tesla OR Cybertruck", "cybertruck": "Cybertruck",
    "porsche": "Porsche", "lamborghini": "Lamborghini", "ferrari": "Ferrari",
    "chrysler": "Chrysler", "subaru": "Subaru", "buick": "Buick", "volkswagen": "Volkswagen OR VW",
}
# Headline words that say a road vehicle was involved, for the narrower baseline.
VEHICLE = ("car OR cars OR truck OR trucks OR pickup OR SUV OR van OR vehicle OR vehicles OR driver OR drivers "
           "OR motorist OR pedestrian OR pedestrians OR bicyclist OR cyclist OR \"hit-and-run\" OR highway OR interstate")
# Model names, from the models behind ~90% of each make's fatal crashes in FARS 2020-2024 (data/fars_models.csv),
# plus Corvette and Tesla's Model X. Headlines that also name the make are already counted, so every model query
# excludes the make's own names.
# Distinctive: the name rarely means anything else in a headline; searched on its own.
DISTINCTIVE = {
    "chevrolet": ["Impala", "Cruze", "Camaro", "Corvette"],
    "ford": ["F-150", "F150", "F-250", "F-350"],
    "toyota": ["Camry", "RAV4", "4Runner", "Prius"],
    "honda": ["CR-V"],
    "nissan": ["Altima", "Sentra", "Maxima", "Xterra"],
    "hyundai": ["Elantra", "Veloster"],
    "kia": ["Sorento", "Sportage"],
    "volkswagen": ["Jetta", "Passat", "Tiguan"],
    "subaru": ["Crosstrek", "Impreza", "WRX"],
    "jeep": ["Grand Cherokee"],
    "chrysler": ["PT Cruiser"],
    "buick": ["LeSabre", "Lucerne"],
    "gmc": ["Savana"],
    "tesla": ["Model 3", "Model Y", "Model S", "Model X"],
    "porsche": ["Macan", "Panamera", "Boxster"],
    "lamborghini": ["Huracan", "Urus"],
}
# Ambiguous: also a place, an ordinary word, a team or a job. Searched only next to a vehicle word ("Tahoe SUV",
# "Pilot driver"), and separately on the bare name, which is sampled and read to estimate how many are real.
AMBIGUOUS = {
    "chevrolet": ["Malibu", "Tahoe", "Silverado", "Colorado", "Suburban", "Equinox", "Trailblazer", "Blazer", "Express"],
    "ford": ["Explorer", "Escape", "Fusion", "Focus", "Mustang", "Ranger", "Edge", "Taurus", "Expedition", "Transit"],
    "toyota": ["Tacoma", "Tundra", "Corolla", "Highlander", "Avalon"],
    "honda": ["Accord", "Civic", "Pilot", "Odyssey"],
    "nissan": ["Rogue", "Frontier", "Titan", "Versa", "Pathfinder", "Armada"],
    "dodge": ["Charger", "Challenger", "Journey", "Dakota", "Durango", "Caravan"],
    "jeep": ["Wrangler", "Cherokee", "Compass", "Liberty", "Patriot"],
    "gmc": ["Sierra", "Yukon", "Terrain", "Acadia", "Envoy"],
    "hyundai": ["Santa Fe", "Tucson", "Sonata", "Accent", "Genesis"],
    "kia": ["Optima", "Forte", "Soul", "Rio", "Sedona"],
    "chrysler": ["Pacifica", "Town and Country", "Sebring", "300", "200"],
    "subaru": ["Forester", "Outback", "Legacy"],
    "buick": ["Enclave", "Encore", "LaCrosse", "Regal", "Century"],
    "volkswagen": ["Beetle", "Golf", "Atlas"],
    "porsche": ["Cayenne"],
}
VEHICLE_WORDS = ["SUV", "pickup", "truck", "sedan", "minivan", "van", "car", "driver"]


def _or(names):
    return " OR ".join(f'"{n}"' if (" " in n or "-" in n) else n for n in names)


def _phrases(names):
    return " OR ".join(f'"{n} {w}"' for n in names for w in VEHICLE_WORDS)


QUERIES = {"baseline": f"article_title:({CRASH})",
           "baseline_vehicle": f"article_title:({CRASH}) AND article_title:({VEHICLE})",
           **{k: f"article_title:({v}) AND article_title:({CRASH})" for k, v in MAKES.items()},
           **{f"{k}_distinct": f"article_title:({_or(v)}) AND article_title:({CRASH}) AND NOT article_title:({MAKES[k]})"
              for k, v in DISTINCTIVE.items()},
           **{f"{k}_phrase": f"article_title:({_phrases(v)}) AND article_title:({CRASH}) AND NOT article_title:({MAKES[k]})"
              for k, v in AMBIGUOUS.items()},
           **{f"{k}_bare": f"article_title:({_or(v)}) AND article_title:({CRASH}) AND NOT article_title:({MAKES[k]}) "
                           f"AND NOT article_title:({_phrases(v)})" for k, v in AMBIGUOUS.items()}}


def key():
    for p in (Path(".env"), Path("../.env")):
        if p.exists():
            for line in p.read_text().splitlines():
                if line.startswith("MEDIACLOUD_API_KEY="):
                    return line.split("=", 1)[1].strip().strip("'\"")
    return os.environ.get("MEDIACLOUD_API_KEY") or sys.exit("MEDIACLOUD_API_KEY not found in .env or environment")


def stop(what, err):
    sys.exit(f"Media Cloud call failed during {what}: {err!r}\nStopping without retrying or switching sources.")


RETRIES, RETRY_WAIT = 3, 300


def call(what, fn):
    """Run one paced API call. Retry only timeouts; stop on anything else."""
    for attempt in range(RETRIES + 1):
        wait()
        try:
            return fn()
        except Exception as e:
            if "Timeout" not in type(e).__name__ or attempt == RETRIES:
                stop(what, e)
            print(f"\n{dt.datetime.now():%Y-%m-%d %H:%M} timeout during {what}; retry {attempt + 1} of {RETRIES} "
                  f"in {RETRY_WAIT} s", flush=True)
            time.sleep(RETRY_WAIT)


def check_collections(directory):
    for cid, name in COLLECTIONS.items():
        got = call(f"collection {cid}", lambda: directory.collection(cid)["name"])
        if got != name:
            sys.exit(f"collection {cid} is named {got!r}, expected {name!r}; fix COLLECTIONS")
        print(f"collection {cid}: {got}")


def counts(mc, names):
    """Daily raw article counts for each query over the whole period: one call per query."""
    out = RAW / "counts.csv"
    done = {r["query"] for r in csv.DictReader(out.open())} if out.exists() else set()
    with out.open("a", newline="") as f:
        w = csv.writer(f)
        if not out.stat().st_size:
            w.writerow(["query", "date", "articles", "fetched"])
        for n in names:
            if n in done:
                continue
            days = call(f"count {n}", lambda: mc.story_count_over_time(QUERIES[n], START, END,
                                                                        collection_ids=list(COLLECTIONS)))
            for d in days:
                w.writerow([n, d["date"].isoformat(), d["count"], dt.date.today().isoformat()])
            f.flush()
            by_year = {}
            for d in days:
                by_year[d["date"].year] = by_year.get(d["date"].year, 0) + d["count"]
            print(f"{n:13}", "  ".join(f"{y}: {c:>7,}" for y, c in sorted(by_year.items())))


def stories(mc, name):
    path, state = RAW / f"{name}.jsonl", RAW / f"{name}.token"
    if path.exists() and not state.exists():
        print(f"{name}: done already")
        return
    token = state.read_text() if state.exists() else None
    n = sum(1 for _ in path.open()) if path.exists() else 0
    with path.open("a") as f:
        while True:
            page, token = call(f"story list {name} after {n:,} stories", lambda: mc.story_list(
                QUERIES[name], START, END, collection_ids=list(COLLECTIONS), pagination_token=token, page_size=1000))
            for s in page:
                f.write(json.dumps({k: str(s.get(k)) if k == "publish_date" else s.get(k)
                                    for k in ("id", "publish_date", "media_name", "url", "title")}) + "\n")
            n += len(page)
            print(f"{name}: {n:,}", end="\r")
            if not token:
                break
            state.write_text(token)
    state.unlink(missing_ok=True)
    print(f"{name}: {n:,} stories")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    names = args or list(QUERIES)
    RAW.mkdir(parents=True, exist_ok=True)
    k = key()
    check_collections(mediacloud.api.DirectoryApi(k))
    mc = mediacloud.api.SearchApi(k)
    counts(mc, names)
    if "--counts-only" not in sys.argv:
        for n in names:
            stories(mc, n)
