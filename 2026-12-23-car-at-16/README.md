# Which US 16- and 17-year-olds have a car, by household income and neighborhood density

Chart (`output/<name>.png`, `output/social-<name>-4x5.png`, `output/og-image.png`): `car-by-income-and-density`.

```
sh inputs/fetch.sh                             # raw/ (not committed), every exact source URL
python -I model/san_mateo.py raw/geo data      # data/san_mateo_density.csv (run before teens.py)
python -I model/teens.py raw data              # data/teen_main_driver.csv, gaps.csv, escort_minutes.csv
python -I model/years.py raw data              # data/by_year.csv
python -I model/crashes.py raw data            # data/teen_driver_deaths.csv
python -I model/deaths_by_mode.py raw data     # data/teen_deaths_by_mode.csv
python charts/charts.py --social               # output/, from data/ alone
```
The models need numpy and pandas.

## Definitions

- **Teens:** ages 16-17, recorded as a child of the survey respondent (92% of all 16- and 17-year-olds, weighted).
- **Has a car:** listed as the main driver of a household vehicle. The survey does not say who owns it or paid for it.
- **Income:** household, 2017 dollars. **Density:** people per square mile in the home census block group, not the city.
- Source: 2017 National Household Travel Survey (NHTS), person weights. MOE is the 90% margin of error, in points.

## Findings: US, 2017

| | Share | SE | MOE | n |
|---|---|---|---|---|
| All | 29.9% | 1.1 | 2.3 | 4,912 |
| Under $50k | 12.0% | 1.4 | 3.0 | 1,222 |
| $150k+ | 52.2% | 2.3 | 5.5 | 1,043 |
| Under $100k | 19.9% | 1.0 | 2.6 | 2,678 |
| $100k+ | 48.5% | 1.3 | 3.7 | 2,140 |
| Under 1,000 people per sq mi | 41.5% | 2.4 | 4.1 | 1,870 |
| 10,000+ | 5.8% | 1.3 | 3.7 | 274 |

**Income and density together** (share, MOE, n):

| People per sq mi | Under $100k | $100k+ |
|---|---|---|
| Under 1,000 | 31.9% (5.1), 1,075 | 59.3% (8.8), 765 |
| 1,000-4,000 | 20.4% (5.1), 828 | 51.8% (6.9), 814 |
| 4,000-10,000 | 11.7% (4.3), 587 | 38.0% (6.5), 477 |
| 10,000+ | 3.3% (3.5), 185 | 13.9% (11.1), 82 |

With 4 income groups, the 10,000+ cells for $100k-150k (n = 45) and $150k+ (n = 37) are too thin to use.

- **Without the New York metro area** (26% of teens in the 10,000+ band), 10,000+ is 7.4% and the density pattern holds.
- **Denser places differ in other ways** (income, race, region). These are patterns, not the effect of density.
- **2009 shows the same pattern.** Its income groups are in `data/by_year.csv`.

## Findings: San Mateo

The city averages ~8,900 people per square mile over its block groups, but the survey's bands describe neighborhoods. Of San Mateo
residents, 7% live in block groups with 1,000-4,000 people per square mile, 38% at 4,000-10,000 and 56% at 10,000+ (2020 census). The
median resident's block group has ~11,100. The band that matches is therefore 4,000 and up, not 4,000-10,000.

| | Under $50k | $150k+ |
|---|---|---|
| US, 4,000-10,000 | 7.3% (MOE 4.7, n = 311) | 47.1% (9.8, 236) |
| US, 4,000 and up | 6.2% (3.4, 429) | 42.3% (9.3, 273) |
| US, 4,000 and up, without New York metro | 6.8% (3.8, 405) | 41.8% (10.1, 250) |
| US rates at San Mateo's own mix of densities | 5.9% (3.4) | 35.7% (12.3) |
| California, 4,000 and up | 4.0% (3.4, 136) | 34.8% (10.3, 113) |

None of these is a San Mateo estimate. The survey has too few San Mateo teens for one.

## Findings: California, 2017

30%, 23%, 20% and 4% from least to most dense (n = 182, 242, 357, 134). California teens are less likely to have a car than
other US teens below 4,000 people per square mile (by ~12 points) and equally likely at 4,000-10,000 (20.2% and 20.4%).

## Findings: change over time

| | Share | SE | n | Teens in a household with a vehicle that has no main driver named |
|---|---|---|---|---|
| 2001 | 36.4% | 1.3 | 3,678 | 28% |
| 2009 | 30.7% | 1.3 | 6,447 | 17% |
| 2017 | 29.9% | 1.1 | 4,912 | 7% |
| 2022 | 32.9% | 3.7 | 340 | 5% |

- In 2001 and 2009 a household could say a vehicle had no main driver. 2017 has no such answer. The earlier shares may be low for that
  reason, so the drop since 2001 is not measured cleanly.
- 2022 can't show a change, or be split by income. Its public file has no density.
- Income cuts are the class edges nearest $50k and $100k in 2017 dollars: $35k and $70k in 2001, $45k and $80k in 2009, $50k and $125k in 2022.

## Findings: parents' driving, 2017

Minutes per day each parent drives to drop off or pick someone up, by age of the youngest child at home.

| Youngest child | Minutes | SE | Parents |
|---|---|---|---|
| 5-11 | 15.9 | 0.6 | 14,101 |
| 12-15 | 15.2 | 0.4 | 8,025 |
| 16-17, unlicensed | 10.5 | 2.2 | 1,347 |
| 16-17, licensed | 7.0 | 0.9 | 2,663 |

These are different families. From 12-15 to 16-17 licensed the difference is 8.2 minutes (MOE 1.6). Among 16- and 17-year-olds,
unlicensed minus licensed is 3.5 (MOE 3.2), so more than half of the 8.2 comes with age, not the license.

## Findings: deaths in crashes with a 16- or 17-year-old driver, 2015-2019 (not charted)

Everyone killed in the crash counts. Being involved doesn't mean being at fault. Deaths per 100,000 people of the driver's age, per year,
by county density (SE):

| People per sq mi in the county | Driver aged 16-17 | Deaths | Driver aged 25-64 |
|---|---|---|---|
| US | 14.1 (0.2) | 5,895 | 16.2 (0.05) |
| Under 100 | 28.9 (0.7) | 2,078 | 30.8 (0.2) |
| 100-500 | 16.2 (0.4) | 2,049 | 18.4 (0.1) |
| 500-2,000 | 9.6 (0.3) | 1,278 | 12.0 (0.1) |
| 2,000-5,000 | 6.7 (0.4) | 431 | 10.2 (0.1) |
| 5,000+ | 2.6 (0.4) | 59 | 5.3 (0.1) |
| 5,000+ without New York City | 4.3 (0.7) | 57 | 6.5 (0.1) |

- **34% of the people killed were the teen driver.** 42% were outside the teen's vehicle: in another one, walking or biking.
- **Density can't be read as the effect of teens having cars.** The rate falls ~11-fold for teen drivers and ~6-fold for adult drivers, so
  much of the pattern is roads, speeds and distances. The teen rate does fall faster.
- County density is not block group density, so these bands don't line up with the chart's.
- Sources: Fatality Analysis Reporting System; Census Bureau county estimates (16-17 is taken as half of ages 14-17). SEs treat crashes as Poisson counts.

## Findings: 16- and 17-year-olds killed in traffic, by how they were traveling, 2015-2019 (not charted)

| | Deaths | Trips in survey | Billion miles a year (SE) | Deaths per 100 million miles (MOE) |
|---|---|---|---|---|
| Car, truck or SUV | 3,362 | 12,580 | 58.5 (5.2) | 1.1 (0.2) |
| Driving a car, truck or SUV | 1,807 | 5,783 | 16.4 (1.2) | 2.2 (0.3) |
| Walking | 391 | 1,419 | 1.9 (0.8) | 4.1 (2.9) |
| Biking | 97 | 154 | 0.14 (0.03) | 14.1 (6.1) |
| Walking or biking | 488 | 1,573 | 2.1 (0.8) | 4.7 (3.2) |

- All 4,159 deaths include 309 others, mostly on motorcycles and off-road vehicles or using skateboards and scooters.
- Miles are from the 2017 travel survey. Walking and biking miles rest on few trips, so the rates are rough. Per mile, biking
  is clearly higher than driving. Walking is higher too, but within the margin of error. The driving row is part of the first row. Walking and biking trips are also much shorter.

## Standard errors

- 2001: 99 jackknife replicates, 98/99. 2009: 100, 99/100. 2017: 98, 6/7 (User's Guide, sec. 7.12). 2022: Taylor linearization.
- In cells with few teens the 2017 replicates understate the error ($150k+ at 10,000+: SE 4.4 on n = 37). `se_eff` is the simple
  formula on the effective sample size (12.8 there). In `teen_main_driver.csv`, MOE uses the larger of the 2.
  The other files use replicates alone.
- Number of children is children under 18 at home, not family size.
