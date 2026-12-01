# Measure RTM vote by transit commuting

Charts of where the November 3, 2026 Regional Transit Measure (Measure RTM) won, by how many workers in each precinct
commute by transit. Watermark: maxmautner.com/rtm-results (the results site; no post yet).

Charts (`output/<name>.png`, `output/social-<name>-4x5.png`):
`yes-by-transit` (yes share in each county's least and most transit-oriented fifths of precincts) and `gap-vs-becerra`
(how far RTM ran behind Becerra for governor, by transit-oriented thirds).

```
sh inputs/fetch.sh                                   # raw/precincts.csv from ../../rtm-results (not committed)
python -I model/groups.py raw/precincts.csv data     # data/yes_by_transit_fifth.csv, data/gap_by_transit_third.csv
python charts/charts.py --social                     # output/
```

## Source

`precincts.csv` comes from the rtm-results repo (`analysis/precincts.csv`, built by `analysis/join_covariates.py`;
its `analysis/README.md` documents every column). It joins:

- **RTM and Governor results** from the five county election offices, semi-official counts as of November 23, 2026.
  Counties certify by December 3. Alameda's Governor results come from its certified Statement of Vote, which
  matches the semi-official RTM counts exactly.
- **Census ACS 2019–23 5-year estimates** by tract (table B08301, means of transportation to work), allocated to
  precincts by land area.

Election results are complete counts, not samples. The commute shares are survey estimates, but the charts group
hundreds of precincts at a time and rank them by commute share rather than report it, so no margins of error are shown.
Precinct-level commute shares are noisy: area allocation blurs tract values, and Santa Clara's precinct shapes are
reconstructed (see the rtm-results README).

## Definitions

- **Precincts**: the 2,242 with at least 100 RTM votes and Census values (2,137,782 votes).
- **Fifths and thirds** are cut separately in each county, sorted by the share of workers who commute by transit, so each
  holds an equal share of that county's RTM votes, not an equal number of precincts. "All five counties" pools the
  county fifths. Cutting within counties keeps San Francisco, which has by far the most transit commuters and the
  highest yes vote, from making up most of the top group: across the region it would be 67% of the top fifth.
- **Yes share**: yes votes over yes plus no.
- **Gap**: Becerra's share of the Becerra + Hilton vote minus RTM's yes share, in percentage points, for each third's
  combined votes. All 2,242 precincts.

## Limits

- Patterns across places, not individual voters. People who ride transit may choose to live near it, so this does not
  show that transit service changes votes.
- Becerra's share rises with transit commuting in Alameda (72% to 91%), Contra Costa and Santa Clara, so part of their
  narrowing gap may be partisanship. In San Mateo, Becerra's share is flat across thirds (75–76%).
- The 2019–23 commute data includes pandemic years.
