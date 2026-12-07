#!/bin/sh
# Download the FARS national CSV files into raw/fars (not committed). Run from the post folder: sh inputs/fetch.sh
# Then: python -I model/fars_makes.py raw/fars data
# The same zips are fetched by 2026-11-02-ca-tx-pedestrians; pointing the model at that folder's raw/fars works too.
set -u
UA='Mozilla/5.0'
mkdir -p raw/fars
for y in $(seq 2020 2024); do
  curl -sfL -A "$UA" -o raw/fars/FARS$y.zip https://static.nhtsa.gov/nhtsa/downloads/FARS/$y/National/FARS${y}NationalCSV.zip ||
    echo "missing: FARS$y.zip"
done
