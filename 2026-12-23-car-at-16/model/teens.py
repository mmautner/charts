"""US 16- and 17-year-olds who are the main driver of a household vehicle, by income and neighborhood density.
usage (from the post folder): python -I model/teens.py raw data
2017 NHTS person, household, vehicle and trip files. Standard errors use the 98 jackknife replicate weights with
the 6/7 multiplier (2017 NHTS User's Guide, sec. 7.12). In cells with few teens the replicates understate the error, so
each row also has se_eff, sqrt(p(1-p) / effective sample), and moe90 uses the larger of the two."""
import sys, zipfile
from pathlib import Path
import numpy as np
import pandas as pd
RAW, OUT = Path(sys.argv[1]), Path(sys.argv[2])
INC, DEN = ["Under $50k", "$50k-100k", "$100k-150k", "$150k+"], ["Under 1,000", "1,000-4,000", "4,000-10,000", "10,000+"]

z = zipfile.ZipFile(RAW / "2017.zip")
rd = lambda f, c: pd.read_csv(z.open(f), usecols=c)
hh = rd("hhpub.csv", ["HOUSEID", "YOUNGCHILD"])
per = rd("perpub.csv", ["HOUSEID", "PERSONID", "R_AGE", "R_RELAT", "DRIVER", "WTPERFIN", "HHFAMINC", "HBPPOPDN", "HHSTATE",
                        "CENSUS_R", "HH_CBSA"])
veh = rd("vehpub.csv", ["HOUSEID", "PERSONID", "WHOMAIN", "VEHAGE"])
trip = rd("trippub.csv", ["HOUSEID", "PERSONID", "WHYTO", "WHYFROM", "DRVR_FLG", "TRVLCMIN"])
main = veh.loc[veh.WHOMAIN.between(1, 90), ["HOUSEID", "WHOMAIN"]].drop_duplicates().rename(columns={"WHOMAIN": "PERSONID"}).assign(car=1)
kids = per[per.R_AGE.between(5, 17)].groupby("HOUSEID").size().rename("k517")    # the person file starts at age 5
per = per.merge(main, how="left", on=["HOUSEID", "PERSONID"]).join(kids, on="HOUSEID").merge(hh, on="HOUSEID")
per["car"] = per.car.fillna(0)
per["licensed"] = (per.DRIVER == 1).astype(float)
per["kids"] = (per.k517.fillna(0) + per.YOUNGCHILD.clip(lower=0)).clip(upper=3)
per["income"] = pd.cut(per.HHFAMINC.where(per.HHFAMINC > 0), [0, 5, 7, 9, 11], labels=INC).astype(object)
per["density"] = pd.cut(per.HBPPOPDN.where(per.HBPPOPDN > 0), [0, 750, 3000, 7000, 1e6], labels=DEN).astype(object)
T = per[per.R_AGE.isin([16, 17]) & (per.R_RELAT == 3)].copy()

# parents, by the age of their youngest child at home, and minutes driven to drop off or pick someone up (purpose 6)
esc = trip[((trip.WHYTO == 6) | (trip.WHYFROM == 6)) & (trip.DRVR_FLG == 1) & (trip.TRVLCMIN > 0)]
esc = esc.groupby(["HOUSEID", "PERSONID"]).TRVLCMIN.sum().rename("minutes").reset_index()
ch = per[per.R_AGE.between(5, 17) & (per.R_RELAT == 3)].groupby("HOUSEID").agg(youngest=("R_AGE", "min"), lic=("licensed", "max")).reset_index()
par = per[per.R_RELAT.isin([1, 2]) & per.R_AGE.between(25, 64) & (per.YOUNGCHILD <= 0)].merge(ch, on="HOUSEID").merge(esc, how="left", on=["HOUSEID", "PERSONID"])
par["minutes"] = par.minutes.fillna(0)
par["group"] = np.select([par.youngest < 12, par.youngest < 16, par.lic == 1], ["youngest 5-11", "youngest 12-15", "youngest 16-17, licensed"], "youngest 16-17, unlicensed")

# replicate weights: 98 columns, kept only for the people used
cols = ["HOUSEID", "PERSONID"] + [f"WTPERFIN{i}" for i in range(1, 99)]
need = set(T.HOUSEID) | set(par.HOUSEID)
with zipfile.ZipFile(RAW / "2017rep.zip") as zr, zr.open("perwgt.csv") as f:
    R = pd.concat(c[c.HOUSEID.isin(need)] for c in pd.read_csv(f, usecols=cols, chunksize=40000))
REP = cols[2:]


def with_reps(d):
    m = d.merge(R, on=["HOUSEID", "PERSONID"], how="left", validate="1:1")
    assert len(m) == len(d) and m[REP].notna().all().all()
    return m.reset_index(drop=True)


T, par = with_reps(T), with_reps(par)
W = lambda d: np.column_stack([d.WTPERFIN, d[REP]])
se_of = lambda v: np.sqrt(6 / 7 * ((v[1:] - v[0]) ** 2).sum())


def shares(d, y="car"):                       # vector: full-sample estimate, then the 98 replicates
    w = W(d); return (w * d[y].to_numpy()[:, None]).sum(0) / w.sum(0)


def neff(d): return d.WTPERFIN.sum() ** 2 / (d.WTPERFIN ** 2).sum()


rows, vec = [], {}
def add(cut, group, d):
    v = shares(d); vec[cut, group] = v; se_eff = np.sqrt(v[0] * (1 - v[0]) / neff(d))
    rows.append(dict(cut=cut, group=group, n=len(d), n_with_car=int(d.car.sum()), n_eff=neff(d), share=v[0], se=se_of(v), se_eff=se_eff,
                     moe90=1.645 * max(se_of(v), se_eff), share_of_teens=d.WTPERFIN.sum() / T.WTPERFIN.sum(), share_licensed=shares(d, "licensed")[0], thin=len(d) < 50))
add("all", "all", T)
for c, o in (("income", INC), ("density", DEN)):
    for g in o: add(c, g, T[T[c] == g])
for a, i in (("Under $100k", INC[:2]), ("$100k+", INC[2:])): add("2 incomes", a, T[T.income.isin(i)])
for g in (1, 2, 3): add("children at home", f"{g}{'+' if g == 3 else ''}", T[T.kids == g])
for a in INC:
    for b in DEN: add("income x density", f"{a} | {b}", T[(T.income == a) & (T.density == b)])
for a, s in (("Under $100k", INC[:2]), ("$100k+", INC[2:])):
    for b in DEN: add("2 incomes x density", f"{a} | {b}", T[T.income.isin(s) & (T.density == b)])
for a in INC: add("income, 4,000+", a, T[(T.income == a) & T.density.isin(DEN[2:])])
for a, i in (("Under $100k", INC[:2]), ("$100k+", INC[2:])): add("2 incomes, 4,000+", a, T[T.income.isin(i) & T.density.isin(DEN[2:])])
ny = T.HH_CBSA.astype(str) == "35620"                     # New York metro: the dominant place among dense block groups
for a in INC: add("income, 4,000-10,000, without NY metro", a, T[(T.income == a) & (T.density == DEN[2]) & ~ny])
for b in DEN: add("density, without NY metro", b, T[(T.density == b) & ~ny])
for a in INC: add("income, 4,000+, without NY metro", a, T[(T.income == a) & T.density.isin(DEN[2:]) & ~ny])
CA = T[T.HHSTATE == "CA"]
add("California", "all", CA)
for b in DEN: add("California density", b, CA[CA.density == b])
for a in INC: add("California income", a, CA[CA.income == a])
for a in INC: add("California income, 4,000-10,000", a, CA[(CA.income == a) & (CA.density == DEN[2])])
for a in INC: add("California income, 4,000+", a, CA[(CA.income == a) & CA.density.isin(DEN[2:])])
for b in DEN: add("US without California density", b, T[(T.HHSTATE != "CA") & (T.density == b)])
# the 4 density bands weighted by where San Mateo residents live (model/san_mateo.py); a mix of US rates, not a local estimate
sm = pd.read_csv(OUT / "san_mateo_density.csv").set_index("band").share
mix = {DEN[1]: sm[DEN[1]], DEN[2]: sm[DEN[2]], DEN[3]: sm["10,000-25,000"] + sm["25,000+"]}
for a in INC:
    v = sum(w * vec["income x density", f"{a} | {b}"] for b, w in mix.items())
    d = T[(T.income == a) & T.density.isin(list(mix))]
    q = np.sqrt(sum(w ** 2 * (lambda c: vec["income x density", c][0] * (1 - vec["income x density", c][0]) /
        neff(T[(T.income == a) & (T.density == b)]))(f"{a} | {b}") for b, w in mix.items()))
    rows.append(dict(cut="US rates at San Mateo's density mix", group=a, n=len(d), n_with_car=int(d.car.sum()), n_eff=np.nan, share=v[0], se=se_of(v),
                     se_eff=q, moe90=1.645 * max(se_of(v), q), share_licensed=np.nan, thin=False))
res = pd.DataFrame(rows); res.to_csv(OUT / "teen_main_driver.csv", index=False, float_format="%.4f")
print(res.round(3).to_string())

g = []
def gap(name, a, b):
    v = vec[a] - vec[b]; g.append(dict(gap=name, points=v[0], se=se_of(v), moe90=1.645 * se_of(v)))
gap("$150k+ minus under $50k, all", ("income", INC[3]), ("income", INC[0]))
gap("under 1,000 minus 10,000+, all", ("density", DEN[0]), ("density", DEN[3]))
for b in DEN: gap(f"$150k+ minus under $50k, {b}", ("income x density", f"{INC[3]} | {b}"), ("income x density", f"{INC[0]} | {b}"))
for b in DEN: gap(f"$100k+ minus under $100k, {b}", ("2 incomes x density", f"$100k+ | {b}"), ("2 incomes x density", f"Under $100k | {b}"))
for a in INC: gap(f"under 1,000 minus 4,000-10,000, {a}", ("income x density", f"{a} | {DEN[0]}"), ("income x density", f"{a} | {DEN[2]}"))
for b in DEN: gap(f"rest of US minus California, {b}", ("US without California density", b), ("California density", b))
gap("California $150k+ minus under $50k, 4,000-10,000", ("California income, 4,000-10,000", INC[3]), ("California income, 4,000-10,000", INC[0]))
gap("$150k+ minus under $50k, 4,000+", ("income, 4,000+", INC[3]), ("income, 4,000+", INC[0]))
gap("2 children minus 3+", ("children at home", "2"), ("children at home", "3+"))


def wls(d, X):                                # coefficients under each weight: linear probability model
    X = X.to_numpy(float); y = d.car.to_numpy(); w = W(d)
    return np.array([np.linalg.solve((X * w[:, [k]]).T @ X, (X * w[:, [k]]).T @ y) for k in range(w.shape[1])])


m = T.dropna(subset=["income", "density"]).reset_index(drop=True)
dum = lambda c, base: pd.get_dummies(m[c]).drop(columns=base).add_prefix(f"{c}:")
X = pd.concat([pd.Series(1, m.index, name="const"), (m.kids == 1).rename("1 child"), (m.kids >= 3).rename("3+ children"), (m.R_AGE == 17).rename("17"),
               dum("income", INC[0]), dum("density", DEN[2]), dum("CENSUS_R", 1)], axis=1)
B = wls(m, X)
for i, c in enumerate(X.columns): g.append(dict(gap=f"model: {c}", points=B[0, i], se=se_of(B[:, i]), moe90=1.645 * se_of(B[:, i])))
G = pd.DataFrame(g); G.to_csv(OUT / "gaps.csv", index=False, float_format="%.4f"); print(G.round(3).to_string(), "model n", len(m))

e = []
ev = {}
for k in ["youngest 5-11", "youngest 12-15", "youngest 16-17, licensed", "youngest 16-17, unlicensed"]:
    d = par[par.group == k]; v = shares(d, "minutes"); ev[k] = v
    e.append(dict(group=k, n_parents=len(d), minutes_per_day=v[0], se=se_of(v), moe90=1.645 * se_of(v)))
v = ev["youngest 12-15"] - ev["youngest 16-17, licensed"]
e.append(dict(group="12-15 minus 16-17 licensed", n_parents=np.nan, minutes_per_day=v[0], se=se_of(v), moe90=1.645 * se_of(v)))
v = ev["youngest 16-17, unlicensed"] - ev["youngest 16-17, licensed"]
e.append(dict(group="16-17 unlicensed minus licensed", n_parents=np.nan, minutes_per_day=v[0], se=se_of(v), moe90=1.645 * se_of(v)))
E = pd.DataFrame(e); E.to_csv(OUT / "escort_minutes.csv", index=False, float_format="%.3f"); print(E.round(2).to_string())

# age of the vehicles these teens mainly drive (median, person-weighted by teen)
tv = veh.merge(T[["HOUSEID", "PERSONID", "WTPERFIN"]], left_on=["HOUSEID", "WHOMAIN"], right_on=["HOUSEID", "PERSONID"])
tv = tv[tv.VEHAGE >= 0].sort_values("VEHAGE"); cw = tv.WTPERFIN.cumsum()
print("median vehicle age", tv.VEHAGE[cw >= cw.iloc[-1] / 2].iloc[0], "vehicles", len(tv), "| identical PERSONID/WHOMAIN on vehicle file:", (veh.PERSONID == veh.WHOMAIN).mean())
r16 = per[per.R_AGE.isin([16, 17])]
print("all 16-17:", len(r16), round(np.average(r16.car, weights=r16.WTPERFIN), 4), "| child of respondent share", round(np.average(r16.R_RELAT == 3, weights=r16.WTPERFIN), 3))
print("NY metro share of 10,000+ teens", round(np.average(ny[T.density == DEN[3]], weights=T.WTPERFIN[T.density == DEN[3]]), 3))
