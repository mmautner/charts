# Caltrain rider growth and added trains, by station

Which Caltrain stations came back after the pandemic, and why? Code and data behind the charts at maxmautner.com/more-trains.

The analysis began with "which stations lost riders to remote work?" Census work-from-home data shows no link to which stations came back, but it
misses most hybrid workers and can't settle the question (findings 1 and 2), so the charts are about added trains.

Charts (`output/<name>.png`, `output/social-<name>-4x5.png`):

- `us-rail-recovery`: trips in the past 12 months as a share of 2019, all 29 large US commuter rail and subway systems.
- `trains-vs-riders`: rider growth across the switch to electric trains against trains added (22 stations).
- `fares-share-of-costs`: fares as a share of operating costs, the same 29 systems, fiscal 2015 to 2025.
- `og-image.png`: 1200×630 link preview of `us-rail-recovery`.
- `us-rail-recovery-interactive.html`: compare any 2 of the 29 systems (Caltrain and BART to start) with the menus, or by hovering over or tapping a line. Built by `charts/interactive.py`.

## Findings

**1. Census work-from-home data shows no link to which stations lost riders, and can't settle the question.** All 29 stations together kept 70% of 2019
Tuesday–Thursday boardings (44,262 of 63,606). Against the change in WFH share: R² = 0.00, n = 29, slope −0.25 (SE 1.09).
Without San Francisco 0.00, without South San Francisco 0.05, electric main line only 0.09 (n = 22). Catchments of 0.75
and 1.5 miles give 0.01 and 0.00. The estimate is loose: for each extra 10 points of working from home, the 90% range runs from
21 points fewer riders kept to 16 points more. It can't rule out a sizable effect in either direction. The measure is weak
for this question: the ACS records how someone got to work most days in the week before the survey, so a hybrid worker
in the office 3 days a week counts as a commuter; the 2020–2024 period averages the lockdown years with 2024; and it counts
workers who live near a station, not riders.

**2. It did change how often people ride, everywhere.** Caltrain's onboard survey: weekday peak riders who ride 5 days a week
fell from 54% (2019, n = 4,332) to 27% (2025, n = 2,129). Among all riders, 48% to 22%. Mondays and Fridays in FY2026 ran
20% below Tuesday–Thursday. A loss spread across every station is invisible to a comparison between stations, so finding 1
is not evidence that remote work cost Caltrain few riders.

**3. Added trains line up with who came back.** Across the switch to electric service (FY2024 to FY2026), growth in riders
against growth in trains: R² = 0.63, n = 22, slope 1.07 (SE 0.19). Without San Francisco 0.66, without South San Francisco
0.58. Stations that got no more trains still grew (the line starts at +76%), from faster trains, the wider recovery and
a change in Caltrain's model (below). Before electric service (2019 to FY2024), trains explain little: R² = 0.11.
Over the whole span, 2019 to FY2026, R² = 0.62 (n = 29), 0.62 without San Francisco and 0.45 without South San Francisco.
Caltrain chose where to add trains, so this is not proof they caused the growth.

**4. New homes near the station explain little.** Homes completed within 1 mile since the 2019 count, as a share of 2015–19
homes: R² = 0.13 (n = 29), 0.17 without San Francisco, 0.10 without South San Francisco. Once trains are counted they add
nothing (slope 0.21, SE 0.71). Within half a mile: R² = 0.07. This is about the pattern across stations; it does not show
that new residents don't ride.

**5. South San Francisco came back before the electric trains did.** In FY2024, all diesel, it had 92% of its 2019 riders
(418 of 453) while the system had 37%. The next station, Belmont, had 63%. Something at that station changed first (see Outliers).

**6. Caltrain went from near the bottom of US rail recovery to near the top.** Trips in the 12 months to June 2024 were 42% of 2019, 25th of
the 29 commuter rail and subway systems with 4 million or more trips in 2019. In the 12 months to October 2026 they were 90%, 6th. BART, in
the same region, went from 43% to 54%. **Caltrain's own ticket-based count is much lower**: 66.8% of pre-pandemic in FY2026, against 80% in NTD, and 79.8% in July to September 2026.
NTD counts riders without fares; the ticket model does not. The chart uses NTD because it is the only count that compares all 29 systems, and its footer gives both. Remote work can't easily explain a split between 2 railroads in one region, but this does not isolate
trains: Caltrain also got faster trains, and it credits gas prices and special events too.

**7. Weekend riders passed their old level at every station.** 11,738 a day in the 2018 count to 21,210 in FY2026, up 81%; San Mateo 420 to 825. All 23
stations with weekend trains in both years are up, so it holds without San Francisco (+84%). Weekend trains: 28 on Saturday and 24 on Sunday in
2018, 32 just before electric service, 66 now. Caltrain's own report says weekends are ~50% above pre-pandemic; that uses its monthly 2019
estimates, not the 2018 count by station.

**8. The longest midday wait (10 am to 3 pm) fell from 60 minutes to 30 at all 22 stations on the electric line.** Both directions, 2019 timetable
against November 2026; at Diridon, counting the Gilroy connector trains, 31 southbound. `data/timetable.csv` has every departure. Trains per station
match the 2019 headcount's train tables and the current schedule at all 22 stations.

**9. Fares cover far less of the cost, mostly because costs rose.** Fares covered 75% of Caltrain's operating costs in FY2019, the most of the 29 systems, and 27% in FY2025, the biggest drop
of the 28 that have reported both years (8th highest now). Fares $102.7M to $58.7M, costs $136.3M to $218.8M, not adjusted for inflation; cost per trip $7.71 to $19.87.
BART fell almost as far, 72% to 27%. Newer, from Caltrain's December 3, 2026 board packet (PDF p. 24): August to October fares of $23.3M against $27.5M in 2019 (85%), and fares at 37% of costs
against 79%. NTD counts 5.10 million trips in those 3 months against 4.78 million in 2019 (107%, not final). On Caltrain's
own ticket-based count, July to September 2026 was 79.8% of pre-pandemic, below the 85% for fares, so "riders are back but fares aren't" holds only on the federal count. On either
count, costs are the larger change: $23.3M at 37% implies ~$63M for the 3 months, against ~$35M in 2019.

**10. Caltrain since 2002.** October 2026 (1.79M trips) is the third-busiest month, after October 2019 and August 2018. The 12-month average is where it was in September
2013. Trips rose 46% from 2004 to 2008, after the Baby Bullet express began in June 2004, and rose just as fast from 2011 to 2016 (+50%) with about the same number of trains,
so the chart does not show that faster trains alone drive ridership.

**11. Midday trips are faster at every station.** Median minutes to San Francisco for trains leaving 10 am to 3 pm, 2019 to now: San Jose Diridon 95 to 78, Palo Alto 62 to 51,
San Mateo 36 to 29. The morning rush (7 to 9 am) is mixed: San Jose Diridon 81 to 74, Belmont 50 to 37, Palo Alto 45.5 to 47. `data/travel_times.csv`.

## Tested and dropped: "railroads that run at midday recovered more"

The federal form shows a strong pattern across the 14 large commuter railroads (trains in operation at midday as a share of the peak, FY2024, against trips kept:
R² = 0.62). Counting trains in their published schedules instead (`model/midday.py`, `data/midday.csv`) weakens it to R² = 0.45, and without Sounder and Virginia Railway Express, the 2 that run
almost no midday trains, to 0.18 (n = 12, 90% range of r from -0.08 to 0.82). The 2 sources disagree for several railroads: the form has Metrolink (Los Angeles) at 36%
in FY2024 and 73% in FY2025, and schedules now put it at 68%, yet it has kept 48% of its trips. FrontRunner (Utah) has the same midday share as Caltrain and has kept 96%. Safe to say: the 2 large
railroads that run almost only at rush hour have kept ~45%, among the lowest. Not safe: that midday service explains who recovered.

`data/regressions.csv` has every full-span fit, `data/regressions_steps.csv` the 2 periods.

## Sources

Raw files go to `inputs/raw/` (gitignored, as in the other posts); `inputs/fetch.sh` downloads them.

| What | Where |
|---|---|
| 2019 ridership | [2019 Annual Passenger Count Key Findings](https://www.caltrain.com/media/1359/download): Attachment 6, Table II (all-day boardings by station, PDF p. 54), Table IV (morning peak on and off, p. 56), Table XXIX and XXX (train-by-train stops, pp. 110–117 and 120–127) |
| FY2026 ridership (July 2025–June 2026) | [Fiscal Year 2026 Annual Ridership Report](https://www.caltrain.com/media/37931), Table 2, "Average Mid-Week Ridership by Origin Station" (p. 15). Same table in the [Oct. 1, 2026 board slides](https://www.caltrain.com/media/37894/download), pp. 10–11 |
| Trains now | [Caltrain GTFS](https://data.trilliumtransit.com/gtfs/caltrain-ca-us/caltrain-ca-us.zip), feed version Nov. 13, 2026, weekday service that began Jan. 31, 2026. San Mateo (104) and Hayward Park (75) match Caltrain's [city handout](https://www.caltrain.com/media/34142/download) |
| FY2024 riders, and what changed in the model | [FY2025 report](https://www.caltrain.com/media/35885), Table 3 (p. 13; FY2024 covers November 2023–June 2024) and section 3.1; [FY2024 report](https://www.caltrain.com/media/34265), section 5 |
| Trains before and after electric service | Caltrain's 2024 city handouts, e.g. [South San Francisco](https://www.caltrain.com/media/32549/download) (60 → 104), [Belmont](https://www.caltrain.com/media/32536/download) (60 → 75). `inputs/fetch.sh` lists all 16. The planned stops match today's GTFS at all 22 stations except Diridon, where GTFS adds the 8 Gilroy connector trains |
| How often people ride | [Triennial Customer Survey, Fall 2025](https://www.caltrain.com/media/37005), question 2 (p. 20 and the table by time of day) |
| Federal ridership | [NTD monthly data](https://data.transportation.gov/resource/8bui-9xvu.json), Caltrain (90134), commuter rail |
| All US rail systems | The same [NTD monthly data](https://data.transportation.gov/resource/8bui-9xvu.json), commuter rail (CR) and heavy rail (HR), July 2018–October 2026 |
| Fares and operating costs | [NTD Time Series 2.1](https://data.transportation.gov/resource/npsm-38gk.json), FY2015–2025; Caltrain [Dec. 3, 2026 board packet](https://www.caltrain.com/media/38148/download), PDF p. 24 |
| Midday trains | [NTD service by time period](https://data.transportation.gov/resource/wwdp-t4re.json); each railroad's GTFS from the [Mobility Database](https://mobilitydatabase.org), Dec. 4, 2026 |
| Weekend riders | FY2026 report, Table 4 (p. 17). Weekend trains in 2018: 2019 count, Attachment 2 (service history); now: GTFS |
| 2019 timetable | Caltrain's [weekday timetable page](https://web.archive.org/web/20190215001335/http://www.caltrain.com/schedules/weekdaytimetable.html), archived Feb. 15, 2019 |
| Homes completed | HCD [Annual Progress Reports, Table A2](https://data.ca.gov/dataset/housing-element-annual-progress-report-apr-data-by-jurisdiction-and-year), certificates of occupancy, downloaded Dec. 4, 2026; ACS B25001 for existing homes |
| Working from home | Census ACS 5-year table B08301, lines 001 and 021, [variance replicate tables](https://www2.census.gov/programs-surveys/acs/replicate_estimates/2024/data/5-year/140/), 2015–2019 and 2020–2024 |
| Tract points | Census Gazetteer files, 2019 and 2024 |
| Commutes and jobs | [LEHD LODES8](https://lehd.ces.census.gov/data/lodes/LODES8/ca/), California: OD main JT00 2019, WAC S000 JT00 2019 and 2024 |
| Montgomery St. BART location | BART API station info |

The 2021–2025 ACS was not on the Census API on Dec. 4, 2026. Rerun when it is: it drops 2020 from the recent period.

## Is 2019 comparable with FY2026?

| | 2019 | FY2026 |
|---|---|---|
| Method | Headcount at every door of every weekday train, each train counted on 2 days | Model from ticket and pass sales (Clipper, machines, app, GoPass). Caltrain has no working automatic passenger counters for official use |
| When | Jan. 22–Feb. 19, 2019, scheduled to avoid Giants games | Whole year, with Giants games, the Super Bowl and the World Cup |
| Days | Tuesday–Thursday | Tuesday–Thursday |
| Misses | Little | Riders without a valid fare; some taps during the Clipper switch from December 2025 |
| Assumes | | 37 trips per monthly pass, 2 per day pass |

Caltrain prints the 2 side by side as "FY26 AMWR % of 2019", so the comparison is the agency's own. It holds for ranking
stations and for large gaps. It does not hold to a few points: treat Hayward Park and Lawrence (102%), Bayshore (99%)
and 22nd Street (96%) as level with 2019. Missed fares push every FY2026 figure down; events push it up, most at San
Francisco. Caltrain publishes no margin of error for either.

**How much does the model undercount?** Systemwide, by comparison with the trips Caltrain reports to the federal government
from sampled ride checks:

| | Model | NTD | Model as a share of NTD |
|---|---|---|---|
| FY2025 | 9.1 million | 11.0 million | 83% |
| FY2026 | 12.6 million | 14.2 million (not yet final) | 89% |

So 70% kept is probably low. By station the undercount is not published and can't be worked out from public data: the sampled
checks only hold systemwide, and the counters on the new trains aren't validated yet. An undercount equal at every station
would lower every percentage and leave the ranking and the R² unchanged.

**Is the federal jump in July 2024 real?** NTD trips rose 21% from June to July 2024, 2 months before electric service. Two independent
sources agree on that quarter: NTD's July–September 2024 is 31% above a year earlier, and Caltrain's ticket-based report (+47% for FY2025, +52.5%
for October–June) implies ~30%, assuming those 3 months were a quarter of FY2024's trips, as in NTD. So the growth began before the electric schedule,
and the chart's 12-month totals show it. Caltrain says NTD is reliable for a year, not a month; the chart uses 12-month totals for that reason.

**FY2024 to FY2026 growth is overstated.** In January 2025 Caltrain raised its estimate of trips per monthly pass from 26 to
37, using a 2024 survey. That lifts growth everywhere, and more at stations with more monthly-pass riders. Caltrain doesn't
publish pass type by station, so the effect on the R² is unknown.

Very small stations, where a few riders move the percentage: San Martin (41 a day), College Park (45), Capitol (56),
Blossom Hill (94).

## Definitions

- **Catchment**: every census tract whose Census internal point (the Gazetteer's "centroid") is within 1 mile of the station
  in a straight line. Catchments of neighboring stations overlap (San Mateo, Hayward Park, Hillsdale). San Martin has no
  tract point within a mile, so it uses the nearest tract. `data/catchment_tracts.csv` lists them all.
- Each ACS period uses its own tract boundaries (2010 tracts, then 2020 tracts), so a catchment's edge can shift slightly.
- **Change in WFH share**: 2020–2024 share minus 2015–2019 share of workers 16 and over, by home address, in percentage
  points. 2020–2024 averages in the 2020–21 peak, so it overstates today's level.
- **Margins**: SEs from the 80 variance replicates on the summed catchment; the 2 periods share no interviews. The SE of the
  change runs from 1.5 to 5.2 points (median 2.3). Every catchment has its SE in `data/stations.csv`.
- **Sample counts**: the Census publishes unweighted counts by county, not tract, so there is no n per catchment. Housing
  units interviewed, 2015–19 and 2020–24: San Francisco 25,383 and 22,724; San Mateo 20,808 and 18,422; Santa Clara 49,751
  and 44,023.
- **Trains**: weekday trains that stop at the station, both directions.
- **Electric main line**: the 22 stations from San Francisco to Diridon, without College Park (4 trains a day). Tamien is out
  because bridge work cut its service.
- **Homes completed**: homes with a certificate of occupancy dated after Feb. 19, 2019, the last day of the 2019 count, through
  the latest city reports (mostly through December 2025), by straight-line distance. Catchments overlap. A building a city
  reported again in a later year (same parcel, date and number of homes) is counted once, which removed 1,551 of 70,472 homes
  in the 3 counties. Two 206-home entries at 401 Willow Ave., Sunnyvale (Lawrence), dated a day apart, are both kept; if they are
  one building, Lawrence has 206 fewer. `data/housing_projects.csv` lists every project of 25 or more homes.

## The job end of the trip (LODES)

Built, not charted. None of these measures explains the spread across all 29 stations (R² of 0.02 or less): the share of
nearby residents whose 2019 job was in downtown San Francisco (tracts within 1 mile of Montgomery St. BART), the average
office-industry share of the tracts they worked in, and the office-industry share of jobs near the station. Office industries: NAICS 51, 52, 54, 55.
LODES places some jobs at a headquarters rather than the actual worksite.

## Outliers

| Station | 2019 → FY2024 → FY2026 | Trains, 2019 → 2024 → now | Homes completed within 1 mile (half a mile) |
|---|---|---|---|
| South San Francisco | 453 → 418 → 1,050 | 46 → 60 → 104 | 875 (714) |
| Belmont | 718 → 454 → 883 | 46 → 60 → 75 | 531 (489) |
| Santa Clara | 1,074 → 595 → 1,215 | 60 → 78 → 90 | 1,027 (354) |
| Tamien | 1,422 → 211 → 153 | 34 → 49 → 46 | 899 (179) |

**South San Francisco.** 3 things changed at once, and public data can't split the credit:

- *Stripe.* Announced in October 2019 that its [~1,000-person San Francisco operation](https://sfist.com/2019/10/24/stripe-is-leaving-its-san-francisco-headquarters-for-south-san-francisco)
  would move from 510 Townsend St. (0.35 miles from the San Francisco Caltrain station) to Oyster Point (1.1 miles from the
  South San Francisco station; straight-line, Census geocoder). Its landlord, Kilroy, says the 2 buildings were
  [delivered to Stripe in November 2021](https://markets.financialcontent.com/prnews.pressre/article/bizwire-2022-1-31-kilroy-realty-corporation-reports-fourth-quarter-financial-results);
  its [latest 10-K](https://s28.q4cdn.com/274719349/files/doc_financials/2026/ar/KRC-2026-10K-Final-Bookmarked-PDF.pdf) lists Stripe at 425,687 square feet.
  The free [Oyster Point shuttle](https://commute.org/route/oyster-point-caltrain/) from the station has a stop named "352 Oyster Point
  (Stripe/Cytokinetics)". LEHD jobs in the tract that covers Oyster Point (06081602300), 2019 to 2024: finance, 435 to 2,576; professional
  and scientific, which includes biotech research, 7,097 to 10,081. The finance jump fits a payments company, but LEHD does not name employers.
- *The station.* A [$96.6 million rebuild](https://www.caltrain.com/news/caltrain-and-city-south-san-francisco-celebrate-completion-station-improvement-project), finished in April 2022, with a center platform and an east-west underpass; the Oyster Point shuttle loads on the far side of it.
- *Trains.* 46 to 60 before electric service, then 104, including a new stop on the Express.

  The timing fits the first 2 for the early recovery (92% in FY2024) and trains for the jump since: its +151% is close to what the line
  predicts for a station that gained 73% more trains. Not public, so not claimed: how many Stripe employees work there or ride Caltrain.

**Belmont.** 2 apartment buildings a short walk from the station, Artisan Crossing (250 homes, January 2024) and The Hayden (177, March 2024).
But riders since FY2024 grew 94%, slightly less than its added trains predict (103%), so the homes don't show up as extra growth. What sets Belmont
apart is that it was already at 63% in FY2024, before most of those homes could have filled. No source found for why.

**Santa Clara.** Like Belmont, ahead early: 55% in FY2024. The 2 big projects nearby opened in March (318 homes) and November (407)
2025. Its +104% since FY2024 is near the line. No source found that Santa Clara University gives students Caltrain passes.

**Tamien.** Down 85% by FY2024, when bridge work had already taken 10 trains off its schedule (September 2023), and again in FY2026, when
electric trains were suspended until Jan. 31, 2026. It was also a park-and-ride: in 2019, 87% of its morning activity was people boarding. Its
Caltrain lot had [275 free spaces, which the apartments planned for the site would displace](https://www.vta.org/sites/default/files/2020-09/Tamien%20Task%204%20Final%20Report.pdf),
and VTA [closed the adjoining dirt lot for good in January 2021](https://www.vta.org/projects/notices/restricted-parking-tamien-station-park-ride-lot-beginning-january-18-2021).
The first 135 homes finished in November 2025. How much of the loss each caused is not known. Riders on the replacement buses aren't counted.

**Millbrae** (60% kept, the least of the large stations except Tamien). It had no more trains after September 2024 (104 before and after) and it is
the BART transfer. BART's own Millbrae station averaged [6,061 weekday exits in FY2019](https://www.bart.gov/sites/default/files/docs/FY%20Avg%20Wkdy%20Exits%20by%20Station_7.xlsx) and
[2,329 in June 2026](https://www.bart.gov/sites/default/files/2026-07/202606%20Monthly%20Ridership%20Snapshot.pdf), 38%, against 51% for all of BART (410,774 and 209,963).
That fits fewer people changing trains there; neither agency publishes transfers.

**Palo Alto** (61%). The line's biggest job destination in 2019: 80% of morning activity was people getting off. It also got no more trains (104 before and after).
Stanford's [hybrid policy](https://adminguide.stanford.edu/chapter-2/subchapter-1/policy-2-1-20) typically sets 2 to 4 days a week on site. No published count of Stanford riders by year was found.

## Not publicly available

Stripe's South San Francisco headcount and how many of its employees ride Caltrain; the ticket model's undercount by station; why Belmont
recovered early.

## Reproduce

```
sh inputs/fetch.sh                     # inputs/raw/ (needs CENSUS_API_KEY for interview counts and housing units)
python -I model/ridership.py           # data/ridership.csv; needs pypdf and pandas
python -I model/catchments.py          # data/catchments.csv, data/catchment_tracts.csv
python -I model/housing.py             # data/housing.csv, data/housing_projects.csv
python -I model/peers.py               # data/peers.csv, data/peers_summary.csv
python -I model/weekend.py             # data/weekend.csv
python -I model/fares.py               # data/fares.csv
python -I model/history.py             # data/history.csv
python -I model/midday.py              # data/midday.csv
python -I model/timetable.py           # data/timetable.csv, data/travel_times.csv; after ridership.py
python -I model/fit.py                 # data/stations.csv, data/regressions.csv, data/regressions_steps.csv
python charts/charts.py --social       # output/, from data/ alone
python charts/interactive.py           # output/us-rail-recovery-interactive.html
```
