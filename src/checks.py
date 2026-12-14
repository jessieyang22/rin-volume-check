"""Rule checks on EPA's public RFS / EMTS tables.

Each check returns a DataFrame of every unit tested with a `status` column
(PASS or FLAG), so a pass is as visible as a failure.
"""
import re

import pandas as pd

# 40 CFR 80.1415(b): equivalence values. EPA's own fuel_category labels carry
# the EV each row was generated under, e.g. "Biodiesel (EV 1.5)". Categories
# without a number (biogas, CNG/LNG, "EV application required") are skipped.
EV_PATTERN = re.compile(r"EV (\d+(?:\.\d+)?)")


def labeled_ev(category: str):
    m = EV_PATTERN.search(str(category))
    return float(m.group(1)) if m else None


def check_equivalence_values(gen: pd.DataFrame, tol: float = 0.005) -> pd.DataFrame:
    """RINs / gallons should equal the EV printed in the fuel category."""
    df = gen.copy()
    df["labeled_ev"] = df["fuel_category"].map(labeled_ev)
    df = df.dropna(subset=["labeled_ev"])
    df = df[df["volume_gal"] > 0]
    df["implied_ev"] = df["rins"] / df["volume_gal"]
    df["rel_dev"] = df["implied_ev"] / df["labeled_ev"] - 1
    df["status"] = (df["rel_dev"].abs() > tol).map({True: "FLAG", False: "PASS"})
    return df


def _by_year_d(df, col, name):
    return df.groupby(["rin_year", "d_code_txt"])[col].sum().rename(name)


def check_generation_tie_out(gen, feed, avail, tol_rins: int = 0) -> pd.DataFrame:
    """Same RIN year x D-code, three tables: monthly generation, feedstock, and
    the Total Available 'Total Generated' column. They should agree."""
    m = pd.concat([
        _by_year_d(gen, "rins", "gen_summary"),
        _by_year_d(feed, "rins", "feedstock_summary"),
        _by_year_d(avail, "total_generated", "available_generated"),
    ], axis=1).fillna(0).astype("int64")
    m = m[(m != 0).any(axis=1)]
    m["gen_minus_available"] = m["gen_summary"] - m["available_generated"]
    m["feed_minus_gen"] = m["feedstock_summary"] - m["gen_summary"]
    bad = (m["gen_minus_available"].abs() > tol_rins) | (m["feed_minus_gen"].abs() > tol_rins)
    m["status"] = bad.map({True: "FLAG", False: "PASS"})
    return m.reset_index()


def check_retire_tie_out(retire, avail, tol_rins: int = 0) -> pd.DataFrame:
    """Sum of retirements by reason should equal 'Total Retired'."""
    m = pd.concat([
        _by_year_d(retire, "rins", "retire_by_reason"),
        _by_year_d(avail, "total_retired", "available_retired"),
    ], axis=1).fillna(0).astype("int64")
    m = m[(m != 0).any(axis=1)]
    m["diff"] = m["retire_by_reason"] - m["available_retired"]
    m["status"] = (m["diff"].abs() > tol_rins).map({True: "FLAG", False: "PASS"})
    return m.reset_index()


def check_balance_identity(avail) -> pd.DataFrame:
    """Generated - Retired = Locked + Unlocked, per year x D-code."""
    m = avail.groupby(["rin_year", "d_code_txt"])[
        ["total_generated", "total_retired", "total_locked", "total_unlocked"]].sum()
    m = m[(m != 0).any(axis=1)]
    m["residual"] = m["total_generated"] - m["total_retired"] - m["total_locked"] - m["total_unlocked"]
    m["status"] = (m["residual"] != 0).map({True: "FLAG", False: "PASS"})
    return m.reset_index()


def explain_with_invalid(gen_tie: pd.DataFrame, retire: pd.DataFrame) -> pd.DataFrame:
    """For flagged generation gaps, show invalid-RIN retirements (reason 50)
    in the same cell, to test whether they explain the gap."""
    inv = retire[retire["reason_code"] == 50].groupby(["rin_year", "d_code_txt"])["rins"].sum()
    out = gen_tie[gen_tie["status"] == "FLAG"].copy()
    out["invalid_rin_retired"] = [int(inv.get((y, d), 0)) for y, d in zip(out.rin_year, out.d_code_txt)]
    out["gap_share_explained"] = (out["invalid_rin_retired"] / -out["gen_minus_available"]).round(3)
    return out
