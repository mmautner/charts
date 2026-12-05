#!/bin/sh
# Download every public input into inputs/raw/ (gitignored). Run from the post folder: sh inputs/fetch.sh
# The unweighted interview counts (B98001) need CENSUS_API_KEY in the environment.
set -eu
R=inputs/raw
get() { mkdir -p "$(dirname "$R/$1")"; [ -s "$R/$1" ] || { curl -fsSL -A "Mozilla/5.0" -o "$R/$1" "$2" && echo "$1"; }; }

# Caltrain ridership
get caltrain_2019_count.pdf      https://www.caltrain.com/media/1359/download    # 2019 Annual Passenger Count Key Findings
get caltrain_planning_sep2026.pdf https://www.caltrain.com/media/37931/download  # Fiscal Year 2026 Annual Ridership Report
get caltrain_fy2026_ridership.pdf https://www.caltrain.com/media/37894/download  # Oct. 1, 2026 board slides (same station table)
# Current schedule. The URL always serves the newest feed; the copy used here is feed_version 13-Nov-2026.
get gtfs/caltrain_gtfs_20261113.zip https://data.trilliumtransit.com/gtfs/caltrain-ca-us/caltrain-ca-us.zip

get caltrain_fy2024_ridership.pdf https://www.caltrain.com/media/34265/download   # FY2024 Annual Ridership Report
get caltrain_fy2025_ridership.pdf https://www.caltrain.com/media/35885/download   # FY2025 (restates FY2024 by station)
get caltrain_survey_2025.pdf      https://www.caltrain.com/media/37005/download   # Triennial Customer Survey, Fall 2025
# Caltrain's 2024 city handouts: weekday stops per station before and after electrification
for m in 32535 32536 32538 32539 32540 32541 32542 32543 32544 32545 32546 32547 32548 32549 32550 34134; do
  get handouts/$m.pdf https://www.caltrain.com/media/$m/download
done
# Federal (NTD) monthly trips, Caltrain rail
[ -s $R/ntd_caltrain.json ] || curl -fsS -G -o $R/ntd_caltrain.json https://data.transportation.gov/resource/8bui-9xvu.json \
  --data-urlencode "\$select=date,upt" --data-urlencode "\$where=ntd_id='90134' AND mode='CR' AND date>='2018-07-01'" \
  --data-urlencode "\$order=date" --data-urlencode "\$limit=500"
# Every US commuter rail and subway system, monthly (NTD), for the peer comparison
[ -s $R/ntd_us_rail.json ] || curl -fsS -G -o $R/ntd_us_rail.json https://data.transportation.gov/resource/8bui-9xvu.json \
  --data-urlencode "\$select=agency,ntd_id,mode,date,sum(upt) as upt,sum(vrh) as vrh,sum(vrm) as vrm" \
  --data-urlencode "\$where=mode in('CR','HR') AND date>='2018-07-01'" --data-urlencode "\$group=agency,ntd_id,mode,date" \
  --data-urlencode "\$order=date" --data-urlencode "\$limit=20000"
# For ideas tested but not charted: yearly costs and fares, trains by time of day, Caltrain trips since 2002
D=https://data.transportation.gov/resource
mkdir -p $R/ntd_annual
[ -s $R/ntd_annual/costs_fares_2015_2025.json ] || curl -fsS -G -o $R/ntd_annual/costs_fares_2015_2025.json $D/npsm-38gk.json \
  --data-urlencode "\$where=mode in('CR','HR') AND report_year>='1991'" --data-urlencode "\$limit=100000"
[ -s $R/ntd_annual/service_by_period_2022_2025.json ] || curl -fsS -G -o $R/ntd_annual/service_by_period_2022_2025.json $D/wwdp-t4re.json \
  --data-urlencode "\$where=mode in('CR','HR')" --data-urlencode "\$limit=20000"
[ -s $R/ntd_caltrain_since_2002.json ] || curl -fsS -G -o $R/ntd_caltrain_since_2002.json $D/8bui-9xvu.json \
  --data-urlencode "\$select=date,sum(upt) as upt" --data-urlencode "\$where=ntd_id='90134' AND mode='CR'" \
  --data-urlencode "\$group=date" --data-urlencode "\$order=date" --data-urlencode "\$limit=500"
get caltrain_board_dec2026.pdf https://www.caltrain.com/media/38148/download    # Dec. 3, 2026 board packet; fares on p. 24

# Caltrain's weekday timetable page as of Feb. 15, 2019 (Internet Archive), during the 2019 count
get timetable/weekday_20190215.html "https://web.archive.org/web/20190215001335id_/http://www.caltrain.com/schedules/weekdaytimetable.html"
# Homes completed: HCD Annual Progress Reports, Table A2 (updated continuously; this copy is from Dec. 4, 2026)
get hcd/tablea2.csv https://publish.data.ca.gov/dataset/81b0841f-2802-403e-b48e-2ef4b751f77c/resource/fe505d9b-8c36-42ba-ba30-08bc4f34e022/download/tablea2.csv
# Documents behind the outlier notes
get context/vta_tamien_access_study.pdf "https://www.vta.org/sites/default/files/2020-09/Tamien%20Task%204%20Final%20Report.pdf"
get context/bart_weekday_exits_by_station.xlsx "https://www.bart.gov/sites/default/files/docs/FY%20Avg%20Wkdy%20Exits%20by%20Station_7.xlsx"
get context/kilroy_2025_10k.pdf https://s28.q4cdn.com/274719349/files/doc_financials/2026/ar/KRC-2026-10K-Final-Bookmarked-PDF.pdf

# ACS variance replicate tables, B08301 (means of transportation to work), California tracts
for y in 2019 2024; do
  get acs/B08301_06_$y.csv.zip https://www2.census.gov/programs-surveys/acs/replicate_estimates/$y/data/5-year/140/B08301_06.csv.zip
  # Unweighted housing-unit interviews. Published for counties, not tracts (the tract values are null).
  [ -s $R/acs/B98001_county_$y.json ] || \
    curl -fsS -o $R/acs/B98001_county_$y.json "https://api.census.gov/data/$y/acs/acs5?get=B98001_002E&for=county:075,081,085&in=state:06&key=$CENSUS_API_KEY"
done
for y in 2019 2024; do   # housing units
  [ -s $R/acs/B25001_$y.json ] || \
    curl -fsS -o $R/acs/B25001_$y.json "https://api.census.gov/data/$y/acs/acs5?get=B25001_001E,B25001_001M&for=tract:*&in=state:06&in=county:075,081,085&key=$CENSUS_API_KEY"
done
# Tract internal points ("centroids")
get geo/gaz_tracts_2019.zip https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2019_Gazetteer/2019_Gaz_tracts_national.zip
get geo/gaz_tracts_2024.zip https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2024_Gazetteer/2024_Gaz_tracts_national.zip

# LEHD LODES8 2019: where residents work, and jobs by industry at the workplace
L=https://lehd.ces.census.gov/data/lodes/LODES8/ca
get lodes/ca_od_main_JT00_2019.csv.gz $L/od/ca_od_main_JT00_2019.csv.gz
get lodes/ca_wac_S000_JT00_2019.csv.gz $L/wac/ca_wac_S000_JT00_2019.csv.gz
get lodes/ca_wac_S000_JT00_2024.csv.gz $L/wac/ca_wac_S000_JT00_2024.csv.gz

# Current schedules of the 14 large commuter railroads (Mobility Database copies, fetched Dec. 4, 2026; the URLs always serve the newest)
for p in 00040CR=mdb-3728 10003CR=mdb-437 20078CR=mdb-524 20080CR=mdb-509 20100CR=mdb-507 30019CR=mdb-503 30034CR=mdb-468 30073CR=tld-61 \
         40077CR=mdb-3671 50118CR=mdb-2854 80001CR=mdb-170 80006CR=mdb-178 90151CR=mdb-96; do
  get peer_gtfs/${p%%=*}.zip https://files.mobilitydatabase.org/${p#*=}/latest.zip || echo "missing: $p"
done
