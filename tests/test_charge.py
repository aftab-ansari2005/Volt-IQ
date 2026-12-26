import pandas as pd

from voltiq.charge import holdout, predictors


def test_trailing_signal_never_crosses_trip_or_uses_future_charge():
    data = pd.DataFrame(
        {
            "trip": ["A", "A", "B"],
            "volts": [310, 380, 320],
            "amps": 10,
            "pack": 25,
            "charge": [90, 89, 20],
        }
    )
    x = predictors(data)
    assert "charge" not in x
    assert x.volts_15.tolist() == [310, 345, 320]


def test_complete_trips_held_out():
    log = pd.DataFrame({"trip": list(range(20)) * 2, "season": (["hot", "cold"] * 10) * 2})
    test = holdout(log)
    assert not set(log.trip[test]).intersection(log.trip[~test])
    assert log.trip[test].nunique() == 4
