# Restaurant and bar sales on streets closed to cars

Chart for the maxmautner.com post [What Happens to Business When You Close a Street to Cars](https://maxmautner.com/2026/02/22/pedestrianization.html).
Built December 24, 2026. It replaces the post's original chart, whose "predicted" sales drops had no source I could find.

    sh inputs/fetch.sh                  # raw/ (not committed); only needed to check the numbers
    python charts/charts.py             # output/, from data/ alone

## Source

New York City Department of Transportation, [Streets for Recovery](https://www.nyc.gov/html/dot/downloads/pdf/streets-for-recovery.pdf), 2022.
Fetched December 24, 2026. `data/open_streets_sales.csv` is typed in from page 15 (sales changes, including the boroughs') and page 10 (street limits).
The rows average to the +19% and -29% the report publishes; `charts.py` stops if they don't.

## Definitions

- **Change in sales**: average quarterly taxable sales of restaurants and bars, March 1, 2020 to August 31, 2021, against
  March 1, 2017 to February 29, 2020. From sales tax records held by the city's Department of Finance.
- **Closed to cars**: Open Streets of the "Full Closure" type that joined early in the study period. The program began in May 2020,
  so the first months of the study period are before any closure. Streets close at set times, not always around the clock.
- **Nearby streets**: similar streets in the same neighborhood that were not Open Streets.
- **Whole borough**: the same change across the borough the street is in.

## Limits

- **Customers may have moved.** The nearby streets did worse than their borough in all 5 neighborhoods. The study doesn't measure whether
  their customers went to the closed streets, and it gives percentages, not dollars, so it can't show whether each pair gained or lost overall.
- **Outdoor dining.** The nearby streets were all chosen for low participation in Open Restaurants, the outdoor dining program. Against
  nearby streets with high participation, sales grew significantly faster on 3 of the 5 Open Streets and about the same on the other 2 (page 16).
  The report doesn't say which.
- **Five streets, picked by the city**, which runs the program. Streets joined it by choice, so they may have differed to begin with.
- **Pandemic period**, restaurants and bars only. It says nothing about other shops or about permanent closures in normal times.
- The report gives no sample counts per street (each has at least 10 tax filers a quarter) and no margins of error.
