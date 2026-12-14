import pathlib
import sys

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
from checks import (check_balance_identity, check_equivalence_values, check_generation_tie_out,  # noqa: E402
                    check_retire_tie_out, explain_with_invalid, labeled_ev)


def test_labeled_ev_parsing():
    assert labeled_ev("Biodiesel (EV 1.5)") == 1.5
    assert labeled_ev("Non-ester Renewable Diesel (EV 1.7)") == 1.7
    assert labeled_ev("Biogas (77,000 Btu LHV/1 gallon)") is None
    assert labeled_ev("Cellulosic Diesel (EV application required)") is None


def test_ev_check_flags_wrong_multiplier():
    gen = pd.DataFrame({"fuel_category": ["Biodiesel (EV 1.5)", "Biodiesel (EV 1.5)", "Biogas"],
                        "rins": [150, 170, 10], "volume_gal": [100, 100, 10]})
    out = check_equivalence_values(gen)
    assert list(out.status) == ["PASS", "FLAG"]  # biogas skipped


def _avail(gen, ret, locked, unlocked, year=2020, d="D4"):
    return pd.DataFrame({"rin_year": [year], "d_code_txt": [d], "total_generated": [gen],
                         "total_retired": [ret], "total_locked": [locked], "total_unlocked": [unlocked]})


def test_generation_tie_out_and_invalid_explainer():
    gen = pd.DataFrame({"rin_year": [2020, 2020], "d_code_txt": ["D4", "D4"], "rins": [60, 30]})
    feed = pd.DataFrame({"rin_year": [2020], "d_code_txt": ["D4"], "rins": [90]})
    avail = _avail(100, 50, 0, 50)
    out = check_generation_tie_out(gen, feed, avail)
    assert out.loc[0, "gen_minus_available"] == -10 and out.loc[0, "status"] == "FLAG"
    retire = pd.DataFrame({"rin_year": [2020], "d_code_txt": ["D4"], "reason_code": [50], "rins": [5]})
    ex = explain_with_invalid(out, retire)
    assert ex.iloc[0].gap_share_explained == 0.5


def test_retire_and_identity():
    avail = _avail(100, 40, 10, 50)
    retire = pd.DataFrame({"rin_year": [2020, 2020], "d_code_txt": ["D4", "D4"], "rins": [30, 10]})
    assert check_retire_tie_out(retire, avail).status.tolist() == ["PASS"]
    assert check_balance_identity(avail).status.tolist() == ["PASS"]
    assert check_balance_identity(_avail(100, 40, 10, 49)).residual.tolist() == [1]


def test_real_data_snapshot():
    """Checks 1 and 4 pass on the committed EPA snapshot; check 2 flags only 2017, 2018, 2022."""
    raw = pathlib.Path(__file__).resolve().parent.parent / "data" / "raw"
    gen = pd.read_csv(raw / "Generation_Summary.csv")
    feed = pd.read_csv(raw / "Feedstock_Summary.csv")
    avail = pd.read_csv(raw / "Total_Available.csv")
    assert (check_equivalence_values(gen).status == "PASS").all()
    assert (check_balance_identity(avail).status == "PASS").all()
    gt = check_generation_tie_out(gen, feed, avail)
    assert set(gt[gt.status == "FLAG"].rin_year) == {2017, 2018, 2022}
    assert (gt.feed_minus_gen == 0).all()
