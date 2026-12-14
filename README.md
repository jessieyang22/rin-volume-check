# rin-volume-check

Rule checks on EPA's public Renewable Fuel Standard (RFS) data: does every RIN reconcile to its gallons, and do EPA's own summary tables agree with each other?

## Why this exists

[Rimba](https://rimba.ai) (YC X25, San Francisco) builds AI compliance software for energy and industrial companies, starting with low-carbon fuels. Per its [YC profile](https://www.ycombinator.com/companies/rimba) and [launch post](https://www.ycombinator.com/launches/NXi-rimba-ai-for-energy-industrial-compliance), it pulls data from PDFs, spreadsheets, SCADA, and ERPs, turns it into report-ready data for programs like the RFS and LCFS, and verifies it against the rules before filing. Its site lists RNG, biodiesel, renewable diesel, SAF, ethanol, and methanol producers as the focus.

This repo is a small, independent version of that "verify against the rules" step, run on the one RFS dataset that is fully public: EPA's EMTS summary tables. It is not affiliated with Rimba and uses none of its data or code.

## What it checks

| # | Check | Rule or identity | Unit |
|---|---|---|---|
| 1 | RINs / gallons = the equivalence value EPA prints in the fuel category | 40 CFR 80.1415 (e.g. biodiesel 1.5, renewable diesel 1.5 to 1.7) | each producer type x month x fuel row |
| 2 | Monthly generation = feedstock summary = "Total Generated" in the Total Available table | same RINs, three tables | RIN year x D-code |
| 3 | Sum of retirements by reason = "Total Retired" | same RINs, two tables | RIN year x D-code |
| 4 | Generated - Retired = Locked + Unlocked | balance identity | RIN year x D-code |

For any check 2 gap, it also looks up invalid-RIN retirements (reason code 50) in the same cell to see how much of the gap they explain.

## Results (EPA snapshot pulled 2026-12-13, data through production month 2026-10)

Full output: [results/summary.md](results/summary.md) and the CSVs in `results/`.

| Check | Units tested | PASS | FLAG |
|---|---|---|---|
| 1. RINs per gallon = labeled EV | 2,843 rows | 2,843 | 0 |
| 2. Generation tie-out across 3 tables | 81 | 70 | 11 |
| 3. Retirements by reason = Total Retired | 79 | 78 | 1 |
| 4. Balance identity | 81 | 81 | 0 |

What that means:

- **Check 1 is clean.** Across 2,843 rows and about 313.8 billion RINs (2010 to 2026), the worst row is 0.017% off its labeled equivalence value. That tolerance is about rounding.
- **Check 2 finds 276,669,304 RINs that appear in "Total Generated" but not in the monthly generation table.** All of it sits in three RIN years: 2017 (225,693,459), 2018 (49,984,139), and 2022 (991,706). Every other year ties to the RIN. The feedstock table matches the monthly table exactly in every cell, so the gap is between the monthly pair and the Total Available table.
- **Invalid-RIN retirements do not close the 2017 gap.** For 2017 D6 the gap is 187,899,768 RINs, and reason-50 retirements in that cell are 14,549,117 (about 8%). EPA's page also mentions a "Total Net Generation Report" (generated minus invalid RINs generated). If the monthly table is net of RINs later found invalid, the gap would be those RINs, and most were removed some way other than a reason-50 retirement. This repo can't tell which from public data.
- **Check 3 has one cell off.** 2025 D6 retirements by reason sum to 776,121 RINs more than Total Retired (12,556,737,490 vs 12,555,961,369, about 0.006%). 2025 compliance is still open, so this may be a timing difference between table refreshes.

## How to run

```bash
pip install pandas requests websocket-client certifi pytest
python3 src/fetch_emts.py    # refresh data/raw from EPA (optional, a snapshot is committed)
cd src && python3 run.py     # writes results/
cd .. && python3 -m pytest -q tests
```

`fetch_emts.py` reads the public Qlik app that EPA embeds on its RIN pages (for example [RINs Generated](https://www.epa.gov/fuels-registration-reporting-and-compliance-help/rins-generated-transactions)). Opening that page gives an anonymous session, the same as any browser. No login or key.

## Data

- Source: U.S. EPA, EMTS public data on the [Public Data for the Renewable Fuel Standard](https://www.epa.gov/fuels-registration-reporting-and-compliance-help/public-data-renewable-fuel-standard) pages. U.S. government work, public domain.
- Tables in `data/raw/`: Generation_Summary (RINs and gallons by producer type, month, fuel), Feedstock_Summary, Total_Available, Retire, Separate.

## Limits

- These are EPA aggregates, not facility filings. A producer-level version of check 1 (RINs vs metered gallons vs feedstock) needs the producer's own records, which is the part Rimba works with.
- Check 2's cause is unknown. The tables could be refreshed on different schedules or define "generated" differently. Nothing here says any RIN was misreported.
- Categories with no fixed EV (biogas, CNG/LNG, "EV application required") are skipped in check 1.
- Tolerance is zero RINs for checks 2 to 4 and 0.5% for check 1.
