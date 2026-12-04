"""California births and deaths per year, 1971-2070, from the California Department of Finance.
Years run July 1 to June 30 and are labeled by the year they end (2021 = July 2020-June 2021).

Estimates (raw/dof/, downloaded from dof.ca.gov/forecasting/demographics/estimates/):
  e6_1970_1990.xlsx   E-6, 1970-1990          years 1971-1990
  e6_1990_2000.xlsx   E-6, 1990-2000          years 1991-1999
  e2_2000_2010.xlsx   E-2, 2000-2010 (revised with the 2010 census)  years 2000-2010
  e6_2010_2019.xlsx   E-6, 2010-2019          years 2011-2019 (July 2019-June 2020 is in none of these files)
  e6_2020_2025.xlsx   E-6, 2020-2025 (Feb 2026)  years 2021-2025
Projections: PCC_Components_of_Change.xlsx, P-CC 2024 baseline, years after the last estimate.
Vital records counts, not samples: no sampling error."""
import re, warnings; warnings.simplefilter("ignore")
import pandas as pd

R = "raw/dof/"
rows = []


def block(df, year_col, b_col, d_col, src):
    """Rows of the California block: from the 'California' label to the next non-empty label."""
    lab = df[0].where(df[0].notna(), "").astype(str).str.strip()
    start = lab[lab.str.lower() == "california"].index[0]
    nxt = lab[(lab.index > start) & (lab != "")].index
    end = nxt[0] if len(nxt) else len(df)
    for _, r in df.loc[start:end - 1].iterrows():
        y = re.fullmatch(r"(\d{4})(\.0)?", str(r[year_col]).strip())
        if y and pd.notna(r[b_col]):
            rows.append(dict(year=int(y.group(1)), births=float(r[b_col]), deaths=float(r[d_col]), source=src))


for sh in ["E-6 70-80", "E-6 80-90"]:
    block(pd.read_excel(R + "e6_1970_1990.xlsx", sh, header=None), 1, 5, 6, "DOF E-6 estimate")
block(pd.read_excel(R + "e6_1990_2000.xlsx", "E-6 90-00", header=None), 1, 5, 6, "DOF E-6 estimate")
x = pd.ExcelFile(R + "e2_2000_2010.xlsx")
for sh in x.sheet_names:
    m = re.fullmatch(r"July (\d{4})-(\d{4}) components", sh)
    if m:
        d = pd.read_excel(x, sh, header=None)
        r = d[d[0].astype(str).str.strip().str.lower() == "california"].iloc[0]
        rows.append(dict(year=int(m.group(2)), births=float(r[6]), deaths=float(r[7]), source="DOF E-2 estimate"))
block(pd.read_excel(R + "e6_2010_2019.xlsx", "E-6 2010-2019 Report", header=None), 1, 5, 6, "DOF E-6 estimate")
block(pd.read_excel(R + "e6_2020_2025.xlsx", "E-6 2020-2025 Report", header=None), 1, 5, 6, "DOF E-6 estimate")

est = pd.DataFrame(rows).sort_values("source").drop_duplicates("year", keep="first")  # E-2 wins in 2000
last = est.year.max()
p = pd.read_excel(R + "PCC_Components_of_Change.xlsx", "California Components of Change", header=2)
p = p[pd.to_numeric(p["End Year"], errors="coerce").notna()]
p = pd.DataFrame(dict(year=p["End Year"].astype(int), births=p.Births.astype(float), deaths=p.Deaths.astype(float),
                      source="DOF P-CC projection"))
out = pd.concat([est, p[p.year > last]]).sort_values("year").reset_index(drop=True)
missing = sorted(set(range(out.year.min(), out.year.max() + 1)) - set(out.year))
print("years:", out.year.min(), "-", out.year.max(), "| missing:", missing, "| last estimate:", last)
out.to_csv("data/births_deaths.csv", index=False)
pk = out.loc[out.births.idxmax()]
print(f"peak births {int(pk.births):,} in {pk.year}")
print(out[out.year.isin([1971, 1980, 1990, 2000, 2010, 2020, 2025, 2030, 2036, 2037, 2038, 2050, 2070])].to_string(index=False))
x = out[out.deaths > out.births]; print("first year deaths > births:", x.year.min())
