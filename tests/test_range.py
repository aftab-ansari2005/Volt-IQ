import pandas as pd
import pytest

from voltiq.range_estimate import remaining_km, trailing_rate


def test_reserve_and_units():
    assert remaining_km(90, 20, 200, 10) == 80
    assert remaining_km(5, 20, 200, 10) == 0
    for invalid in [0, -80, float("nan")]:
        with pytest.raises(ValueError):
            remaining_km(80, 20, invalid)


def test_rate_stays_unknown_until_distance_and_excludes_charging():
    log = pd.DataFrame(
        {
            "trip": "A",
            "meters": [250, 250, 0],
            "wh": [50, 50, -11],
            "plug": [False, False, True],
        }
    )
    rate = trailing_rate(log)
    assert pd.isna(rate[0]) and pd.isna(rate[2])
    assert rate[1] == 200
