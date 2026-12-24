#!/bin/sh
# Downloads the source report to raw/ (not committed). data/open_streets_sales.csv was typed in from its pages 10 and 15.
set -e
cd "$(dirname "$0")/.."
mkdir -p raw
curl -fL -o raw/streets-for-recovery.pdf https://www.nyc.gov/html/dot/downloads/pdf/streets-for-recovery.pdf
