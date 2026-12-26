#!/bin/sh
# Download what the model scripts read into raw/ (not committed, ~1.9 GB). Run from the post folder: sh inputs/fetch.sh
# Files already in raw/ are kept.
set -u
mkdir -p raw/geo
get() { [ -s "$1" ] || curl -sfL -A 'Mozilla/5.0' -o "$1" "$2" || echo "missing: $1"; }

# National Household Travel Survey public-use files and replicate weights
N=https://nhts.ornl.gov
get raw/2017.zip $N/assets/2016/download/csv.zip
get raw/2017rep.zip $N/assets/2016/download/ReplicatesCSV.zip
get raw/2009.zip $N/2009/download/Ascii.zip
get raw/2009rep.zip $N/2009/download/ReplicatesASCII.zip
get raw/2001.zip $N/2001/download/Ascii.zip
get raw/2001rep.zip $N/2001/download/replicates_ascii.zip
get raw/2022.zip $N/assets/2022/download/csv.zip
# codebooks and guides: $N/assets/codebook_v1.2.xlsx, $N/assets/2017UsersGuide.pdf (sec. 7.12), $N/2009/pub/UsersGuideV2.pdf,
# $N/2001/usersguide/UsersGuide.pdf, $N/assets/2022/doc/codebook.xlsx

# San Mateo: 2020 census block groups in the county, and the city boundary
T=https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb
get raw/geo/blockgroups.json "$T/tigerWMS_Census2020/MapServer/8/query?where=STATE%3D%2706%27+AND+COUNTY%3D%27081%27&outFields=GEOID,INTPTLAT,INTPTLON,POP100,AREALAND&returnGeometry=false&f=json"
get raw/geo/place.json "$T/Places_CouSub_ConCity_SubMCD/MapServer/4/query?where=GEOID%3D%270668252%27&outFields=NAME,GEOID&outSR=4326&f=geojson"

# Fatal crashes (FARS), and county populations by age and land area
mkdir -p raw/fars raw/county
for y in 2015 2016 2017 2018 2019; do
  get raw/fars/FARS$y.zip https://static.nhtsa.gov/nhtsa/downloads/FARS/$y/National/FARS${y}NationalCSV.zip
done
for s in 01 02 04 05 06 08 09 10 11 12 13 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 32 33 34 35 36 37 38 39 40 41 42 44 45 46 47 48 49 50 51 53 54 55 56; do
  get raw/county/agesex-$s.csv https://www2.census.gov/programs-surveys/popest/datasets/2010-2019/counties/asrh/cc-est2019-agesex-$s.csv
done
get raw/county/gazetteer.zip https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2019_Gazetteer/2019_Gaz_counties_national.zip
