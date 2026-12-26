import pandas as pd

from voltiq.explore import profiles


def test_charging_excluded_from_drive_consumption():
    data = pd.DataFrame(
        {
            "trip": "A01",
            "season": "Summer",
            "samples": 10,
            "meters": [10, 0],
            "wh": [2, -8],
            "in_wh": [0, 8],
            "parked": [False, True],
            "plug": [False, True],
            "outside": 18,
            "pack": 25,
            "speed": [36, 0],
            "charge": [50, None],
        }
    )
    row = profiles(data).iloc[0]
    assert row.wh_km == 200
    assert row.missing_seconds == 1
    assert row.moving_in_kwh == 0


def test_stale_plateau_excluded_but_moving_sensors_kept():
    from voltiq.explore import frozen

    log = pd.DataFrame(
        {"trip": "B09", "volts": 389.2, "amps": 92.9, "charge": float("nan"), "samples": 10},
        index=range(35),
    )
    log.loc[0, "charge"] = 35
    log.loc[34, "amps"] = 80
    assert frozen(log).sum() == 33
    assert not frozen(log.iloc[:25]).any()
