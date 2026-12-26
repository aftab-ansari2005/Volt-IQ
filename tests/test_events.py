import pandas as pd

from voltiq.events import changes


def test_detect_rising_draw_inside_one_drive():
    x = pd.DataFrame(
        {
            "trip": ["A", "B", "B", "B"],
            "volts": [400, 390, 382, 395],
            "amps": [0, -45, -100, 10],
            "pack": 20,
        }
    )
    change = changes(x)
    assert change.index.tolist() == [2]
    assert change.loc[2, "drop"] == 8
    assert change.loc[2, "step"] == 55
