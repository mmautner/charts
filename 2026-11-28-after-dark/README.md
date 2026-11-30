# Deaths of people on foot, by light, hour, and clock change

Code and data behind the maxmautner.com post "Darkness kills pedestrians". Short URL: maxmautner.com/after-dark.
The post uses `sunset-heatmap`, `dst-5pm` and `speed-limits`.

Charts (`output/<name>.png`, `output/social-<name>-4x5.png`, `output/og-image.png`):
`sunset-heatmap`, `dst-5pm`, `speed-limits`, plus unused candidates `clock-changes` and `after-dark-vs-daylight`
(per million residents).

```
sh inputs/fetch.sh                                   # raw/fars/FARS2010-2024.zip (not committed)
python -I model/fars_light.py raw/fars data          # data/light_by_year, heatmap, sunset, clock_*, after_sunset, speed_limit .csv
python -I model/population.py raw/census data        # data/population.csv
python -I model/findings.py                          # data/findings.csv, printed
python charts/charts.py --social                     # output/
```

The FARS zips are the same ones `2026-11-02-ca-tx-pedestrians` downloads, so
`python -I model/fars_light.py ../2026-11-02-ca-tx-pedestrians/raw/fars data` works without downloading them again. Same for
the census files: `python -I model/population.py ../2026-11-02-ca-tx-pedestrians/raw/census data`.

## Source

NHTSA Fatality Analysis Reporting System (FARS), national CSV files for 2010–2024 (final), from
`https://static.nhtsa.gov/nhtsa/downloads/FARS/<year>/National/FARS<year>NationalCSV.zip`. FARS is a census of
fatal crashes on public roads, not a sample, so the figures have no sampling error. Small cells are still noisy from
year to year, which is why the charts pool years.

Population: Census Bureau 2010–2020 intercensal state estimates (`sc-est2020int-alldata6.csv`, summed over age and race)
for 2010–2019, and Vintage 2025 state estimates (`NST-EST2025-ALLDATA.csv`) for 2020–2024; 50 states and DC.

## Definitions

- **Person on foot**: `PER_TYP = 5` (pedestrian), killed (`INJ_SEV = 4`). Bicyclists and other non-occupants are not included.
- **Light**: `LGT_COND` from the crash record. Dark = 2, 3, 6 (dark not lighted, dark lighted, dark unknown lighting);
  daylight = 1; dawn or dusk = 4, 5; unknown otherwise (under 1%).
- **Hour** is the crash's local clock time (`HOUR`). Deaths with unknown hour or date are left out of the heatmap and
  clock-change charts (360 of 66,370 in 2015–2024).
- **Clock changes**: second Sunday in March, first Sunday in November (the rules since 2007). Week 0 starts on that Sunday.
- **Sunset line**: for each day of year, the clock time of sunset (NOAA approximation, sun 0.833° below the horizon) at each
  2015–2024 crash location, weighted by deaths and averaged over the years using each year's actual clock-change dates.
  Time zones are assigned by state (majority zone for split states such as Tennessee, Kentucky, Indiana, the Florida panhandle);
  Arizona and Hawaii have no daylight saving time. Crashes with unknown coordinates are left out of the line only.
- **Hours after sunset** (heatmap title): each death's local clock time (`HOUR`, `MINUTE`) minus sunset at that crash's own
  coordinates and date, same method. 65,726 of the 66,370 deaths in 2015–2024 have a known place and minute.
- **Clock-change chart**: deaths by clock hour in the 7 days before and the 7 days starting on the change, 2010–2024
  (105 days per row). Sunrise and sunset there are death-weighted averages over crash places for those same days.
  Night shading starts at sunset (ends at sunrise) and fades over 30 minutes, about the length of civil twilight.
- **Speed limit** (`speed-limits`): `VSPD_LIM` for the vehicle that struck the pedestrian (`STR_VEH`), the posted limit
  where that vehicle was. 0 (no statutory limit), 98 and 99 count as unknown: 4% of after-dark deaths, 9% of daylight.
  The 60 mph-or-more group is mostly freeways, where arterial redesign doesn't apply.
- **Per resident**: deaths divided by resident population. This is the chance of being killed, per person, not per walk.

## Findings (data/findings.csv)

Every headline is tested again without California, Texas and Florida, the 3 states with the most deaths (36% of the 2024 total).

| | US | US without CA, TX, FL |
|---|---|---|
| Deaths that came in the 3 hours after sunset, 2015–2024 | 37% | 37% |
| Fall back: deaths per day 5–6pm, week before → week after | 0.36 → 2.43 (6.7×) | 0.25 → 1.72 (7.0×) |
| Spring forward: deaths per day 6–7am, week before → week after | 0.51 → 1.22 (2.4×) | 0.33 → 0.75 (2.3×) |
| After dark, per million residents, 2010 → 2024 | 9.8 → 15.8 (+62%) | 8.6 → 13.8 (+60%) |
| Daylight, per million residents, 2010 → 2024 | 3.5 → 4.1 (+17%) | 3.5 → 3.9 (+14%) |
| Share of the 2010–24 rise in deaths that happened after dark | 85% | 84% |
| After dark, 2015–2024: on roads posted 40 mph or more | 69% | 66% |
| Daylight, 2015–2024: on roads posted 40 mph or more | 48% | 46% |
| After dark, 2015–2024: on roads posted 25 mph or less | 7% | 9% |
| After-dark deaths, 2010 → 2024 | 3,030 → 5,383 (+78%) | 1,962 → 3,385 (+73%) |
| Daylight deaths, 2010 → 2024 | 1,092 → 1,401 (+28%) | 790 → 970 (+23%) |
| Fall back: 5–8pm deaths per day, week before → week after | 5.3 → 7.9 (+48%) | 3.4 → 5.2 (+52%) |
| Fall back: 5–8am deaths per day, week before → week after | 3.4 → 2.0 (−41%) | 2.3 → 1.3 (−44%) |
| Fall back: all-hours deaths per day, 3 weeks before → 3 weeks after | 20.5 → 20.3 | 13.3 → 13.2 |
| Spring forward: 5–8pm per day, week before → week after | 4.2 → 1.7 (−60%) | 2.7 → 1.2 (−57%) |
| Spring forward: 5–8am per day, week before → week after | 1.5 → 2.7 (+83%) | 0.8 → 1.7 |

All of these survive leaving out the 3 biggest states.

**The spike in the first week after spring forward is darkness, not lost sleep.** Morning (5–8am) deaths in the dark go from
89 to 208 (15 years combined), while morning deaths in daylight stay at 33 and 33, and midday (9am–4pm) deaths barely move
(1.93 → 1.98 a day). If lost sleep were the cause, daylight and midday deaths would rise too. The spike fades over the next
weeks because sunrise moves more than a minute earlier each day in March, so the 5–8am window gets lighter.

## Limitations

- **The clock change moves deaths; it doesn't clearly add or remove them.** The fall all-hours total is flat. The spring
  total falls about 10%, but deaths are already falling as days lengthen, so this comparison can't separate the clock change
  from the season. Don't claim year-round daylight saving time would save lives on net; IIHS (Woods, Weast & Monfort,
  *Journal of Safety Research*, 2025) found a small net effect.
- **Per resident, not per walk.** The trend chart divides by population, so population growth (10% since 2010) doesn't
  drive it. Nothing in FARS says how many people walk at each hour, so the heatmap partly shows when people are out.
  Some of the after-dark rise could be more walking at night. The clock-change chart avoids this, because the same
  people make the same trips a week apart and only the light changes.
- "After dark" mixes lit and unlit streets.
- Hit-and-run (about 1 in 4 of these deaths since 2020) and the type of vehicle that struck the person are already
  published by IIHS and the AAA Foundation, so they're left out here.
