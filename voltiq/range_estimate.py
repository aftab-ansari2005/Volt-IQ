"""Energy-budget scenarios for an assumed constant consumption rate."""

import math

import numpy as np


def remaining_km(soc: float, capacity: float, wh_km: float, reserve: float = 10):
    if not all(math.isfinite(v) for v in [soc, capacity, wh_km, reserve]):
        raise ValueError("Inputs must be finite")
    if not (0 <= soc <= 100 and 0 <= reserve <= 100 and capacity > 0 and wh_km > 0):
        raise ValueError("Invalid percentage, battery capacity or consumption")
    return round(capacity * 10 * max(soc - reserve, 0) / wh_km, 1)


def trailing_rate(log):
    """Last five minutes. Require 500 m of movement and no recharge in the window."""
    roll = log.groupby("trip")[["wh", "meters", "plug"]].rolling(300, min_periods=1).sum()
    roll.index = roll.index.droplevel(0)
    rate = 1000 * roll.wh / roll.meters.replace(0, np.nan)
    return rate.where((roll.meters >= 500) & (roll.plug == 0) & (rate > 0)).reindex(log.index)
