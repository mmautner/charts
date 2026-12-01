#!/usr/bin/env sh
# Copy the joined precinct table from the rtm-results repo into raw/ (not committed).
# precincts.csv is built there by analysis/join_covariates.py; see that repo's analysis/README.md.
# Uses a local checkout at ../../rtm-results (or $RTM_RESULTS) if there is one, otherwise downloads it from GitHub.
set -eu
cd "$(dirname "$0")/.."
mkdir -p raw
src="${RTM_RESULTS:-../../rtm-results}/analysis/precincts.csv"
if [ -f "$src" ]; then
  cp "$src" raw/precincts.csv
else
  curl -fL -o raw/precincts.csv https://raw.githubusercontent.com/mmautner/rtm-results/main/analysis/precincts.csv
fi
