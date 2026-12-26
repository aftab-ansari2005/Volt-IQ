"""Rank unusual voltage drops under load. These are inspection cues, not fault labels."""

import numpy as np
import pandas as pd
from sklearn.linear_model import HuberRegressor

from voltiq.charge import holdout
from voltiq.explore import load


def changes(log):
    delta = log.groupby("trip")[["amps", "volts"]].diff()
    step = -delta.amps
    return pd.DataFrame(
        {
            "step": step,
            "thermal": step * (20 - log.pack),
            "drop": -delta.volts,
        }
    ).loc[(step >= 25) & (log.amps < 0)]


def flags(log):
    sample = changes(log)
    train = ~holdout(log).loc[sample.index]
    x = sample[["step", "thermal"]]
    fit = HuberRegressor(max_iter=500).fit(x[train], sample["drop"][train])
    residual = sample["drop"] - fit.predict(x)
    cutoff = np.quantile(residual[train], 0.995)
    keep = (residual > cutoff) & (sample["drop"] > 0)
    events = log.loc[residual[keep].index, ["trip", "sec", "speed", "pack"]].copy()
    events["extra_v"] = residual
    events["drop_v"] = sample["drop"]
    events["load_step_a"] = sample.step
    return events.round(2), round(float(cutoff), 2)


if __name__ == "__main__":
    events, threshold = flags(load())
    print(len(events), "candidates above", threshold, "V")
    print(events.nlargest(3, "extra_v").to_string(index=False))
