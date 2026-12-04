"""Estimates for charts 1-3 from ACS PUMS 2020-2024 housing records (owner-occupied homes).
Writes data/tax_rate_by_age.csv, data/even_share_by_age.csv, data/break_65_by_income.csv.

usage (from the post folder): python model/estimates.py   (needs raw/ from inputs/fetch_pums.py)

Definitions
- Tax rate: property tax paid (TAXAMT) / owner's estimate of home value (VALP), same survey year.
- Even rate: total property tax / total home value among owners in the same PUMA (Census area of
  ~100,000+ people), so local voter-approved add-ons are held constant. "Above/below even share" is
  an owner's tax minus the even rate times their home's value, in 2024 dollars. Within each PUMA it
  sums to zero by construction.
SEs: 80 replicate weights, SE = sqrt(4/80 * sum((rep - full)^2)). n = unweighted sample households.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pums import load, HW, R, se, AGE_LABELS, STATE_NAMES, THIN

DATA = Path(__file__).resolve().parent.parent / "data"
INC_BINS = [-np.inf, 50e3, 100e3, 200e3, np.inf]
INC_LABELS = ["Under $50,000", "$50,000-$99,999", "$100,000-$199,999", "$200,000 or more"]


def wmedians(x, W):
    """Weighted median of x under the full weight and each replicate (array of R+1)."""
    i = np.argsort(x, kind="stable")
    x, W = x[i], W[i]
    cw = W.cumsum(0) / W.sum(0)
    return np.array([x[np.searchsorted(cw[:, j], 0.5)] for j in range(W.shape[1])])


def wmeans(x, W):
    return (W * x[:, None]).sum(0) / W.sum(0)


def tax_rate_by_age(o):
    rows = []
    for st, d in o.groupby("state"):
        young = d[d.age_grp == "Under 35"]
        base = wmedians(young.rate.to_numpy(float), young[HW].to_numpy(float))
        for a in AGE_LABELS:
            s = d[d.age_grp == a]
            m = wmedians(s.rate.to_numpy(float), s[HW].to_numpy(float))
            rel = m / base
            rows.append(dict(state=st, age=a, rate_pct=m[0] * 100, rate_se=se(m[0], m[1:]) * 100,
                             rel_to_under35_pct=rel[0] * 100, rel_se=se(rel[0], rel[1:]) * 100, n=len(s)))
    return pd.DataFrame(rows)


def even_share(o):
    g = o.assign(wt=o.WGTP * o.tax, wv=o.WGTP * o.value).groupby(["st", "PUMA"])[["wt", "wv"]].sum()
    o = o.join((g.wt / g.wv).rename("even_rate"), on=["st", "PUMA"])
    o["vs_even"] = o.tax - o.value * o.even_rate
    rows = []
    for grp, d in [(s, o[o.state == s]) for s in STATE_NAMES.values()] + \
                  [("Six other states combined", o[o.st != "ca"])]:
        for a in AGE_LABELS:
            s = d[d.age_grp == a]
            m = wmeans(s.vs_even.to_numpy(float), s[HW].to_numpy(float))
            rows.append(dict(state=grp, age=a, dollars=m[0], se=se(m[0], m[1:]), n=len(s)))
    return o, pd.DataFrame(rows)


def break_65_by_income(o):
    ca = o[(o.st == "ca") & (o.HHLDRAGEP >= 65)].copy()
    ca["inc"] = ca.HINCP * ca.ADJINC / 1e6
    ca["income"] = pd.cut(ca.inc, INC_BINS, labels=INC_LABELS)
    ca["below"] = (-ca.vs_even).clip(lower=0)        # dollars paid below an even share (0 if above)
    W = ca[HW].to_numpy(float)
    tot = (W * ca.below.to_numpy()[:, None]).sum(0)
    owners = W.sum(0)
    rows = []
    for lab in INC_LABELS:
        d = ca[ca.income == lab]
        Wd = d[HW].to_numpy(float)
        avg = wmeans(d.below.to_numpy(float), Wd)
        sh = (Wd * d.below.to_numpy()[:, None]).sum(0) / tot
        so = Wd.sum(0) / owners
        rows.append(dict(income=lab, avg_break=avg[0], avg_break_se=se(avg[0], avg[1:]),
                         share_of_break_pct=sh[0] * 100, share_of_break_se=se(sh[0], sh[1:]) * 100,
                         share_of_owners_pct=so[0] * 100, share_of_owners_se=se(so[0], so[1:]) * 100,
                         n=len(d)))
    return pd.DataFrame(rows)


def main():
    h = load()
    o = h[h.owner].copy()
    t1 = tax_rate_by_age(o)
    o, t2 = even_share(o)
    t3 = break_65_by_income(o)
    for t, name in [(t1, "tax_rate_by_age"), (t2, "even_share_by_age"), (t3, "break_65_by_income")]:
        t["thin"] = t["n"] < THIN
        t.round(4).to_csv(DATA / f"{name}.csv", index=False)
        print(f"\n{name}  (thin cells: {int(t.thin.sum())})")
        print(t.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
