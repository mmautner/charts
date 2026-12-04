# California taxes the newcomers it needs (2026-12-01)

Charts for [maxmautner.com/prop-13-age](https://maxmautner.com/prop-13-age): what California homeowners pay in property
tax by age, compared with Colorado, Massachusetts, New Jersey, New York, Oregon and Washington; births and deaths;
voting by age; and the number of children and people 65 and older.

## Rebuild
    python inputs/fetch_pums.py        # ACS PUMS 2020-2024 housing files -> raw/ (~255 MB, gitignored)
    python model/estimates.py          # -> data/tax_rate_by_age.csv, even_share_by_age.csv, break_65_by_income.csv
    python model/ownership.py          # ACS B25007 from the Census API, saved by hand in raw/b25007 -> data/ownership_by_age.csv
    python model/voters.py             # CPS Nov. supplement table 4c (raw/cps) -> data/cps_*.csv
    python model/turnout.py            # CPS table 4c + Nov. 2022/2024 microdata (raw/cps) -> data/turnout_by_age.csv
    python model/projections.py        # DOF estimates by age, P-2B (raw/dof; files listed in the script) -> data/dof_under18_65plus.csv, dof_ages_2020_2070.csv
    python model/births_deaths.py      # DOF E-6, E-2, P-CC (raw/dof; files listed in the script) -> data/births_deaths.csv
    python charts/charts.py --social   # -> output/

## Sources
- U.S. Census Bureau, ACS PUMS 2020-2024 5-year housing files; ACS 1-year table B25007, 2005-2024.
- U.S. Census Bureau, CPS November Voting and Registration Supplement, Table 4c, 2012-2024.
- California Department of Finance: E-6 and E-2 estimates; estimates by single year of age, 1970-2019; P-2B and P-CC projections (2024 baseline).
- Cross-check: LAO, "Common Claims About Proposition 13," September 19, 2016.
