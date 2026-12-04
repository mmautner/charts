"""Load the ACS PUMS 2020-2024 housing extracts and estimate medians, shares and totals with
replicate-weight standard errors: SE = sqrt(4/80 * sum((rep - full)^2)).

Every estimate carries n, the unweighted count of sample households in the cell; cells with
n < 50 get thin=True.
"""
from pathlib import Path

import numpy as np
import pandas as pd

R = 80
HW = ["WGTP"] + [f"WGTP{i}" for i in range(1, R + 1)]
THIN = 50
RAW = Path(__file__).resolve().parent.parent / "raw"

STATE_NAMES = {"ca": "California", "ma": "Massachusetts", "wa": "Washington",
               "co": "Colorado", "ny": "New York", "nj": "New Jersey", "or": "Oregon"}
AGE_BINS = [0, 35, 45, 55, 65, 75, 85, 200]
AGE_LABELS = ["Under 35", "35-44", "45-54", "55-64", "65-74", "75-84", "85+"]
MV_LABELS = {1: "Under 1 yr", 2: "1-2 yrs", 3: "2-4 yrs", 4: "5-9 yrs",
             5: "10-19 yrs", 6: "20-29 yrs", 7: "30+ yrs"}


def se(full, reps):
    reps = np.asarray(reps, dtype=float)
    return float(np.sqrt(4 / R * np.sum((reps - full) ** 2)))


def load(states=STATE_NAMES):
    parts = []
    for st in states:
        d = pd.read_pickle(RAW / f"h_5yr_2024_{st}.pkl")
        d["st"] = st
        parts.append(d)
    h = pd.concat(parts, ignore_index=True).copy()
    h["place"] = np.where(h["st"] == "ca", "California", "Comparison states")
    h["state"] = h["st"].map(STATE_NAMES)
    h["owner"] = h["TEN"].isin([1, 2])
    h["age_grp"] = pd.cut(h["HHLDRAGEP"], AGE_BINS, right=False, labels=AGE_LABELS)
    h["mv_grp"] = pd.Categorical(h["MV"].map(MV_LABELS), list(MV_LABELS.values()), ordered=True)
    adj = h["ADJHSG"] / 1e6                       # to 2024 dollars
    h["value"] = h["VALP"] * adj
    h["tax"] = h["TAXAMT"] * adj
    h["rate"] = h["TAXAMT"] / h["VALP"]           # same-year ratio, no adjustment needed
    h["kids"] = h["HUPAC"].isin([1, 2, 3])
    h["la"] = (h["st"] == "ca") & h["PUMA"].str.zfill(5).str.startswith("037")
    return h


def _key(by, key):
    if by is None:
        return {}
    by = [by] if isinstance(by, str) else by
    key = key if isinstance(key, tuple) else (key,)
    return dict(zip(by, key))


def _groups(df, by):
    return [((), df)] if by is None else df.groupby(by, observed=True)


def median(df, col, by=None):
    """Weighted median of df[col], with replicate SEs."""
    rows = []
    for key, d in _groups(df, by):
        d = d.dropna(subset=[col]).sort_values(col)
        x = d[col].to_numpy(float)
        W = d[HW].to_numpy(float)
        cw = W.cumsum(0) / W.sum(0)
        med = np.array([x[np.searchsorted(cw[:, j], 0.5)] for j in range(R + 1)])
        rows.append({**_key(by, key), "est": med[0], "se": se(med[0], med[1:]), "n": len(d)})
    out = pd.DataFrame(rows)
    out["thin"] = out["n"] < THIN
    return out


def share(df, flag, by=None):
    rows = []
    for key, d in _groups(df, by):
        W = d[HW].to_numpy(float)
        f = d[flag].to_numpy(float)[:, None]
        r = (W * f).sum(0) / W.sum(0)
        rows.append({**_key(by, key), "est": r[0], "se": se(r[0], r[1:]), "n": len(d),
                     "n_flag": int(d[flag].sum())})
    out = pd.DataFrame(rows)
    out["thin"] = out["n_flag"] < THIN
    return out


def total(df, col, by=None):
    rows = []
    for key, d in _groups(df, by):
        W = d[HW].to_numpy(float)
        t = (W * d[col].to_numpy(float)[:, None]).sum(0)
        rows.append({**_key(by, key), "est": t[0], "se": se(t[0], t[1:]), "n": len(d)})
    out = pd.DataFrame(rows)
    out["thin"] = out["n"] < THIN
    return out


def mean(df, col, by=None):
    rows = []
    for key, d in _groups(df, by):
        W = d[HW].to_numpy(float)
        x = d[col].to_numpy(float)[:, None]
        m = (W * x).sum(0) / W.sum(0)
        rows.append({**_key(by, key), "est": m[0], "se": se(m[0], m[1:]), "n": len(d)})
    out = pd.DataFrame(rows)
    out["thin"] = out["n"] < THIN
    return out
