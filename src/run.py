"""Run every check on data/raw and write results/."""
import pathlib

import pandas as pd

from checks import (check_balance_identity, check_equivalence_values, check_generation_tie_out,
                    check_retire_tie_out, explain_with_invalid)

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW, OUT = ROOT / "data" / "raw", ROOT / "results"


def load():
    return {n: pd.read_csv(RAW / f"{n}.csv") for n in
            ["Generation_Summary", "Feedstock_Summary", "Total_Available", "Retire", "Separate"]}


def fmt(n):
    return f"{n:,.0f}"


def main():
    OUT.mkdir(exist_ok=True)
    t = load()
    gen, feed, avail, ret = t["Generation_Summary"], t["Feedstock_Summary"], t["Total_Available"], t["Retire"]

    ev = check_equivalence_values(gen)
    gt = check_generation_tie_out(gen, feed, avail)
    rt = check_retire_tie_out(ret, avail)
    bi = check_balance_identity(avail)
    ex = explain_with_invalid(gt, ret)

    ev.to_csv(OUT / "ev_check.csv", index=False)
    gt.to_csv(OUT / "generation_tie_out.csv", index=False)
    rt.to_csv(OUT / "retire_tie_out.csv", index=False)
    bi.to_csv(OUT / "balance_identity.csv", index=False)
    ex.to_csv(OUT / "generation_gaps_vs_invalid.csv", index=False)

    last = gen.sort_values(["rin_year", "production_month"]).iloc[-1]
    lines = ["# Results", "",
             f"Data pulled from EPA EMTS public tables. Latest production month in the generation table is "
             f"{int(last.rin_year)}-{int(last.production_month):02d}.", "",
             "| Check | Units tested | PASS | FLAG |", "|---|---|---|---|"]
    for name, df in [("1. RINs per gallon = labeled equivalence value (row level)", ev),
                     ("2. Generation tie-out across 3 tables (year x D-code)", gt),
                     ("3. Retirements by reason = Total Retired (year x D-code)", rt),
                     ("4. Generated - Retired = Locked + Unlocked (year x D-code)", bi)]:
        lines.append(f"| {name} | {len(df)} | {(df.status == 'PASS').sum()} | {(df.status == 'FLAG').sum()} |")
    lines += ["", f"Check 1 worst deviation: {ev.rel_dev.abs().max():.5%} of the labeled EV "
                  f"across {len(ev):,} rows and {fmt(ev.rins.sum())} RINs.", "",
              "## Check 2 flags (RINs)", "",
              "| RIN year | D-code | Monthly generation | Total Available 'generated' | Gap | Invalid-RIN retirements same cell |",
              "|---|---|---|---|---|---|"]
    for r in ex.itertuples():
        lines.append(f"| {r.rin_year} | {r.d_code_txt} | {fmt(r.gen_summary)} | {fmt(r.available_generated)} | "
                     f"{fmt(r.gen_minus_available)} | {fmt(r.invalid_rin_retired)} |")
    by_year = ex.groupby("rin_year")["gen_minus_available"].sum()
    lines += ["", "Gap by year: " + ", ".join(f"{y} {fmt(v)}" for y, v in by_year.items()),
              f"Total gap: {fmt(ex.gen_minus_available.sum())} RINs.", "", "## Check 3 flags (RINs)", "",
              "| RIN year | D-code | Sum of retire reasons | Total Retired | Diff |", "|---|---|---|---|---|"]
    for r in rt[rt.status == "FLAG"].itertuples():
        lines.append(f"| {r.rin_year} | {r.d_code_txt} | {fmt(r.retire_by_reason)} | {fmt(r.available_retired)} | {fmt(r.diff)} |")
    (OUT / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
