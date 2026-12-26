import pandas as pd
import pytest

from voltiq.sessions import sessions


def test_episodes_split_by_drive_and_interruption():
    data = pd.DataFrame(
        {
            "trip": ["B01", "B01", "B01", "B01", "B02"],
            "sec": [0, 1, 2, 3, 0],
            "plug": [True, True, False, True, True],
            "samples": 10,
            "wh": -3,
            "watts": -10800,
            "pack": 4,
        }
    )
    found = sessions(data)
    assert found.start.tolist() == [0, 3, 0]
    assert found.received_kwh.sum() == pytest.approx(0.012)
    assert found.mean_kw.tolist() == [10.8] * 3
    assert sessions(data.assign(plug=False)).empty
