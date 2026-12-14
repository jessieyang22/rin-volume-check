# Results

Data pulled from EPA EMTS public tables. Latest production month in the generation table is 2026-10.

| Check | Units tested | PASS | FLAG |
|---|---|---|---|
| 1. RINs per gallon = labeled equivalence value (row level) | 2843 | 2843 | 0 |
| 2. Generation tie-out across 3 tables (year x D-code) | 81 | 70 | 11 |
| 3. Retirements by reason = Total Retired (year x D-code) | 79 | 78 | 1 |
| 4. Generated - Retired = Locked + Unlocked (year x D-code) | 81 | 81 | 0 |

Check 1 worst deviation: 0.01746% of the labeled EV across 2,843 rows and 313,765,936,981 RINs.

## Check 2 flags (RINs)

| RIN year | D-code | Monthly generation | Total Available 'generated' | Gap | Invalid-RIN retirements same cell |
|---|---|---|---|---|---|
| 2017 | D3 | 250,624,473 | 251,905,084 | -1,280,611 | 40,073 |
| 2017 | D4 | 3,848,913,464 | 3,883,915,030 | -35,001,566 | 16,804,657 |
| 2017 | D5 | 143,646,572 | 145,158,086 | -1,511,514 | 84,468 |
| 2017 | D6 | 15,109,202,482 | 15,297,102,250 | -187,899,768 | 14,549,117 |
| 2018 | D3 | 312,348,198 | 312,710,478 | -362,280 | 9,969 |
| 2018 | D4 | 3,873,220,242 | 3,881,363,667 | -8,143,425 | 16,303,582 |
| 2018 | D6 | 15,148,806,254 | 15,190,284,688 | -41,478,434 | 5,925,383 |
| 2022 | D3 | 668,620,752 | 668,671,787 | -51,035 | 5,286,255 |
| 2022 | D4 | 5,787,259,573 | 5,787,360,700 | -101,127 | 7,866,957 |
| 2022 | D5 | 343,161,862 | 343,308,175 | -146,313 | 6,928,395 |
| 2022 | D6 | 14,551,146,820 | 14,551,840,051 | -693,231 | 13,290,051 |

Gap by year: 2017 -225,693,459, 2018 -49,984,139, 2022 -991,706
Total gap: -276,669,304 RINs.

## Check 3 flags (RINs)

| RIN year | D-code | Sum of retire reasons | Total Retired | Diff |
|---|---|---|---|---|
| 2025 | D6 | 12,556,737,490 | 12,555,961,369 | 776,121 |
