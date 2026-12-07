# News stories about crashes, by car make

Do US headlines name some car makes in crash stories far more often than their share of fatal crashes would predict?
Code and data behind the charts at maxmautner.com/crash-headlines.

Charts (`output/<name>.png`, `output/social-<name>-4x5.png`):

- `crash-stories-by-make`: news stories about crashes per 100 fatal crashes, 19 makes, 2020–2024, with 90% intervals.
- `tesla-self-driving`: Tesla's rate with all crash headlines and without those that mention Autopilot,
  self-driving, driverless, autonomous or driver-assistance software, beside the makes around it.
- `stories-vs-crashes`: crash news stories against fatal crashes, one dot per make, 2020–2024, both on log scales.
- `og-image.png`: 1200×630 link preview: fatal crashes and crash headlines for Chevrolet and Ferrari.

Make logos identify each make. They are the makes' trademarks and are not stored here: `charts/charts.py` lists the
Wikimedia file for each one and downloads it into `logos/` (ignored by git) on first run.

## Findings

**1. Six makes get most of the crash headlines.** Lamborghini, Ferrari, Tesla, Porsche, Jeep and Kia had 73% of the
crash stories naming one of the 19 makes or their models, 2020–2024, and 9% of the fatal crashes. Each had 2 or more
stories per 100 fatal crashes.

**2. For the other 13, headlines rarely name the car.** They ran from 0.12 to 0.80 stories per 100 fatal crashes: ~820
stories against 167,639 fatal crashes, ~1 story for every 200 fatal crashes. These are 13 of the 15 makes with the most
fatal crashes; the other 2 are Jeep and Kia.

Stories per 100 fatal crashes, with 90% intervals (stories are after the false-positive adjustment, below):

| Make | Stories | Fatal crashes | Per 100 fatal crashes | 90% interval | Coverage ratio |
|---|---|---|---|---|---|
| Lamborghini | 181 | 17 | 1,065 | 691–1,762 | 659 |
| Ferrari | 59 | 10 | 590 | 326–1,233 | 365 |
| Tesla | 940 | 627 | 150 | 122–182 | 93 |
| Porsche | 118 | 273 | 43 | 35–53 | 27 |
| Jeep | 717 | 8,552 | 8.4 | 7.8–9.0 | 5.2 |
| Kia | 138 | 6,726 | 2.1 | 1.6–2.5 | 1.3 |
| Chevrolet | 269 | 33,515 | 0.80 | 0.71–0.92 | 0.50 |
| Ford | 226 | 31,546 | 0.72 | 0.63–0.82 | 0.44 |
| Subaru | 23 | 3,446 | 0.67 | 0.46–0.95 | 0.41 |
| Volkswagen | 16 | 3,158 | 0.51 | 0.33–0.79 | 0.31 |
| Dodge | 55 | 11,973 | 0.46 | 0.36–0.60 | 0.28 |
| Hyundai | 30 | 7,614 | 0.39 | 0.28–0.55 | 0.24 |
| Ram | 15 | 3,921 | 0.38 | 0.20–0.59 | 0.24 |
| Toyota | 76 | 24,382 | 0.31 | 0.25–0.38 | 0.19 |
| Honda | 50 | 16,783 | 0.30 | 0.23–0.39 | 0.18 |
| Buick | 10 | 3,482 | 0.29 | 0.15–0.47 | 0.18 |
| Chrysler | 8 | 3,804 | 0.21 | 0.11–0.38 | 0.13 |
| Nissan | 31 | 15,603 | 0.20 | 0.14–0.27 | 0.12 |
| GMC | 10 | 8,412 | 0.12 | 0.06–0.20 | 0.07 |

From reading the headlines: Lamborghini and Ferrari rest on 17 and 10 fatal crashes, and most of their stories are about
crashes nobody died in, many involving athletes and entertainers. About 2 in 3 of Kia's mention a stolen Kia, most of them in
2023. About 1 in 4 of Tesla's mention Autopilot or self-driving. Chevrolet's come mostly from Corvette and Camaro
headlines that don't name Chevrolet; Ford's from the make name, the F-series and the Mustang.

The coverage ratio is a make's share of crash stories among the 19 makes divided by its share of their fatal crashes, so
1.0 means named in proportion. Because the top 6 take 73% of the stories, every other make falls below 1. The chart
uses stories per 100 fatal crashes, which doesn't change when a make is added or dropped. `data/coverage_ratio.csv`.

**3. The pattern holds under every alternative tried** (`data/coverage_sensitivity.csv`): make names only, no model names
(Chevrolet falls to 0.14, Ford to 0.33); distinctive model names only; no false-positive adjustment; adjusting every make
with unread stories; counting federal-investigation headlines; also counting lawsuits, business news and reports on many
crashes; raw articles instead of stories; and dropping each make's busiest news week. In every version the same 6 makes
lead in the same order and stay above 2 stories per 100 fatal crashes, and none of the other 13 rises above 1.3.
Headlines can't be reliably placed, so the usual test without the dominant place is replaced by dropping each make's
busiest week, which for several makes is a single celebrity or viral crash.

**4. Self-driving headlines explain only part of Tesla's count.** 299 of Tesla's ~1,120 stories mention Autopilot,
self-driving, driverless, autonomous or driver-assistance software (8 for all other makes together). Without them, Tesla
has 110 stories per 100 fatal crashes (90% interval 89–132), against 150 with them: still third, behind
Lamborghini and Ferrari, and ~137 times Chevrolet's rate. `data/coverage_ratio_no_self_driving.csv`.

`data/coverage_ratio_tesla_year.csv` has the same measure for Tesla by year.

## Method

**Fatal crashes.** NHTSA's Fatality Analysis Reporting System (FARS), national files 2020–2024 (`inputs/fetch.sh`).
Vehicles with body types 1–49 (cars, SUVs, pickups, vans), make from the vehicle identification number (`VPICMAKENAME`;
FARS's own `MAKENAME` puts Tesla under "other" and Ram under Dodge). A crash counts once for each make involved. The 19
makes: the 15 with the most fatal crashes, plus Tesla, Porsche, Lamborghini and Ferrari. Of 189,208 fatal crashes,
160,916 involved a car, SUV, pickup or van of known make (`data/fars_totals.csv`). Models by make: `data/fars_models.csv`.

**News stories.** Media Cloud's "United States - National" and "United States - State & Local" collections, articles
published 2020–2024 (`inputs/mediacloud_fetch.py`), searched on the headline only for a crash word (crash, crashes,
crashed, collision, collisions, killed, kills, dies, died, dead, fatal, fatally, struck, wreck, wrecks, wrecked) and:

- the make (with Chevy, VW and Cybertruck as alternate names; Cybertruck counts as Tesla), or
- one of its models without the make: the models behind ~90% of each make's fatal crashes in FARS, plus Corvette and
  Tesla's Model X. Names that rarely mean anything else (Corvette, Camaro, F-150, Camry, Prius, Altima, Jetta, Model 3)
  are searched on their own. Names that are also places, words, teams or jobs (Malibu, Tahoe, Silverado, Mustang, Pilot,
  Civic, Charger, Dakota, Tucson) are searched two ways: next to a vehicle word ("Tahoe SUV", "Charger driver"), and on
  their own, as "bare" names.

**Tagging.** Each headline gets one tag, checked in a fixed order (`model/rules.py`, `model/classify.py`): not the make
(a person, place, newspaper or verb: Whitey Ford, Dodge County, "ram"), motor racing, not a road crash (films, plants,
planes, storms), recall, crash test, federal investigation, business (stock, sales, dealers, lawsuits not about one
crash), product discontinued, reports on many crashes, no crash word, abroad, and crash. Only `crash` counts.
`data/headlines_by_make.csv` has every make, tag and year.

**Stories.** Articles of one make and tag whose normalized headlines are near-identical (60% word overlap, or 90% of one
headline's words inside the other's) and published within 3 days of each other count as one story, whether they named
the make or a model.

**False positives.** 2,488 headlines were read one at a time
(`model/validate.py`; see Second reader, below, for who read them). A story read and found wrong counts 0; read and found right, 1. Stories no one read count at the
share found right in a sample:

- Make names: rounds 1 and 2 were used to write the tagging rules; round 3, drawn after they were frozen, gives the
  rate. Unread stories count (1 − rate) when the rate is above 10%: Ford 40% (12 of 30; mostly people named Ford),
  Porsche 23% (7 of 30; mostly crashes abroad), Tesla 17% (5 of 30). `data/validation.csv`.
- Model names, round 4 (`data/validation_models.csv`): distinctive names were right 29 of 30 times for Chevrolet and
  Toyota and 19 of 19 for Ford; Buick's Lucerne (Lucerne Valley, CA) was never right. Ambiguous names next to a vehicle
  word were right 10–17% of the time ("Colorado driver" is usually the state).
- Bare ambiguous names (`model/bare.py`): each make's are split into headlines with a vehicle cue ("a Tacoma", "stolen
  Tundra", "Corolla crashes"), all other Mustang headlines (Ford), all other Charger and Challenger headlines (Dodge), all
  other Silverado, Trailblazer, Blazer and Equinox headlines (Chevrolet), and everything else. Real crashes turned up in
  Ford's cue group (21 of 60) and Mustang group (32 of 44), Dodge's (5 of 60; 7 of 68, all read), Chevrolet's (1 of 60;
  2 of 123, all read), Toyota's (1 of 17) and GMC's (1 of 24). The "everything else" groups held no real crash in any
  make's sample (0 of 414), so their share is pooled across makes.

**Second reader.** The first reading of every checked headline was done by an AI model (Claude, from
Anthropic), judging whether each was about one US road crash, or person struck, involving a vehicle of that make.
The author, Max Mautner, then read 100 of those headlines blind (35 make names, 30 model names, 35 bare
names) and agreed with the first reading on 94 of 99 he decided. The 5 disagreements were talked through; 2 first
readings changed (a Paul Walker anniversary story and a "Santa Fe SUV" crash) and 3 stood (a product announcement, a
racetrack crash and a crash in Melbourne, Australia). `data/second_reader.csv`.

**Intervals.** 90% intervals from 2,000 bootstrap draws that resample calendar weeks of news, redraw each adjusted
make's false-positive rate and each model group's share right from its sample (Beta, k + 0.5, n − k + 0.5), and redraw
each make's fatal-crash count from a Poisson distribution (`model/ratios.py`).

## Limitations

- Headlines only. A story that names the car only in its text is missed, for every make alike. Models outside the
  ~90% of each make's fatal crashes searched are missed too.
- These counts are far below all coverage, and are meant for comparing makes, not as totals. Media Cloud collects a
  large set of US outlets, not all of them, and only headlines with both the make or a model and a crash word count. Three
  well-covered Tesla crashes, as found in the data (articles before copies are merged):

  | Crash | Articles | Outlets |
  |---|---|---|
  | Spring, Texas, with no one in the driver's seat, April 2021 | 148 | 116 |
  | Piedmont, California, Cybertruck, November 2024 | 15 | 8 |
  | Angela Chao, Texas, February 2024 | 8 | 8 |

  Most headlines about the last two named the town or the person, not the car.
- FARS counts only fatal crashes; news covers nonfatal crashes too. Stories per 100 fatal crashes is a rate of
  coverage, not the share of fatal crashes that were covered.
- Interest in a make for other reasons (its stock, its chief executive, Autopilot and self-driving software) can raise
  how often editors put its name in a crash headline. This measures how often a make is named, not why.
- Media Cloud's collections are not every US outlet, and their coverage changes over time.
- Tagging rules miss some real crashes (a car through a dealership's doors can be tagged business), which isn't measured.
- A headline naming two makes counts once for each.
- Media Cloud's terms allow sharing counts but not article text, so headlines and URLs stay out of this repository.

## Reproduce

```
bash inputs/fetch.sh                                   # FARS 2020-2024 into raw/fars
python inputs/mediacloud_fetch.py                      # needs MEDIACLOUD_API_KEY in .env; ~2 calls a minute
python -I model/fars_makes.py raw/fars data
python -I model/classify.py raw/mediacloud data
python -I model/validate.py raw data                   # needs the checked samples in raw/validation
python -I model/ratios.py raw data
python charts/charts.py --social
```

`mediacloud_fetch.py` needs the `mediacloud` Python package (version 5.2). Charts re-render from `data/` alone.
