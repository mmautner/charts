#!/usr/bin/env python3
"""Download ACS PUMS 2020-2024 5-year housing files for California and comparison states
(high-cost states with no Prop 13-style acquisition-value assessment) and keep the columns
the model reads. Raw zips (~255 MB) and extracts stay in raw/ (gitignored).

Source: U.S. Census Bureau, American Community Survey Public Use Microdata Sample,
  https://www2.census.gov/programs-surveys/acs/data/pums/2024/5-Year/csv_h<st>.zip
Data dictionary:
  https://www2.census.gov/programs-surveys/acs/tech_docs/pums/data_dict/PUMS_Data_Dictionary_2020-2024.txt

Usage:  python inputs/fetch_pums.py            (writes raw/h_5yr_2024_<st>.pkl)
"""
import shutil
import sys
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

STATES = ["ca", "ma", "wa", "co", "ny", "nj", "or"]
URL = "https://www2.census.gov/programs-surveys/acs/data/pums/2024/5-Year/csv_h{st}.zip"
RAW = Path(__file__).resolve().parent.parent / "raw"

R = 80
HW = ["WGTP"] + [f"WGTP{i}" for i in range(1, R + 1)]
COLS = ["SERIALNO", "STATE", "PUMA", "TYPEHUGQ", "NP", "TEN", "VALP", "TAXAMT", "HHLDRAGEP",
        "MV", "BDSP", "BLD", "HUPAC", "NOC", "R65", "HINCP", "ADJHSG", "ADJINC"] + HW


def download(url, dest):
    if dest.exists():
        return dest
    print(f"downloading {url}", file=sys.stderr, flush=True)
    tmp = dest.with_suffix(".part")
    with urllib.request.urlopen(url, timeout=900) as r, open(tmp, "wb") as f:
        shutil.copyfileobj(r, f)
    tmp.rename(dest)
    return dest


def extract(zpath):
    with zipfile.ZipFile(zpath) as z:
        name = next(n for n in z.namelist() if n.endswith(".csv"))
        with z.open(name) as f:
            df = pd.read_csv(f, usecols=COLS, dtype={"SERIALNO": str, "PUMA": str})
    return df[(df["TYPEHUGQ"] == 1) & (df["NP"] > 0)]   # occupied housing units only


def main():
    RAW.mkdir(exist_ok=True)
    for st in STATES:
        out = RAW / f"h_5yr_2024_{st}.pkl"
        if out.exists():
            continue
        df = extract(download(URL.format(st=st), RAW / f"csv_h{st}_2024_5yr.zip"))
        df.to_pickle(out)
        print(f"{st}: {len(df):,} occupied households", file=sys.stderr, flush=True)


if __name__ == "__main__":
    main()
