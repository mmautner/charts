#!/bin/sh
# Download the FARS national CSV files into raw/fars (not committed). Run from the post folder: sh inputs/fetch.sh
# Then: python -I model/fars_light.py raw/fars data
# The same zips are fetched by 2026-11-02-ca-tx-pedestrians; pointing the model at that folder's raw/fars works too.
set -u
UA='Mozilla/5.0'
mkdir -p raw/fars
for y in $(seq 2010 2024); do
  curl -sfL -A "$UA" -o raw/fars/FARS$y.zip https://static.nhtsa.gov/nhtsa/downloads/FARS/$y/National/FARS${y}NationalCSV.zip ||
    echo "missing: FARS$y.zip"
done

# Census population, 2010-2019 intercensal and 2020-2024 Vintage 2025. Then: python -I model/population.py raw/census data
P=https://www2.census.gov/programs-surveys/popest/datasets
mkdir -p raw/census
curl -sfL -A "$UA" -o raw/census/sc-est2020int-alldata6.csv $P/2010-2020/intercensal/state/asrh/sc-est2020int-alldata6.csv ||
  echo "missing: sc-est2020int-alldata6.csv"
curl -sfL -A "$UA" -o raw/census/NST-EST2025-ALLDATA.csv $P/2020-2025/state/totals/NST-EST2025-ALLDATA.csv ||
  echo "missing: NST-EST2025-ALLDATA.csv"
