"""Causal estimates of the BMS charge signal from independently measured sensors."""

import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures, StandardScaler

from voltiq.explore import load


def holdout(log):
    drives = log[["trip", "season"]].drop_duplicates().sort_values("trip")
    _, test = train_test_split(drives, test_size=0.2, stratify=drives.season, random_state=91)
    return log.trip.isin(test.trip)


def predictors(log):
    sensors = log[["volts", "amps", "pack"]].copy()
    for window in [15, 90]:
        recent = log.groupby("trip")[["volts", "amps"]].rolling(window, min_periods=1).mean()
        recent.index = recent.index.droplevel(0)
        sensors = sensors.join(recent.add_suffix(f"_{window}"))
    return sensors


def estimate(log):
    features = predictors(log)
    test = holdout(log)
    valid = log.charge.notna()
    train = valid & ~test
    check = valid & test
    model = make_pipeline(
        StandardScaler(), PolynomialFeatures(2, include_bias=False), Ridge(alpha=40)
    )
    model.fit(features[train], log.charge[train])
    charge = pd.Series(model.predict(features).clip(0, 100), index=log.index)
    metrics = {
        "test_trips": sorted(log.loc[test, "trip"].unique()),
        "observations": int(check.sum()),
        "mae_pp": round(mean_absolute_error(log.charge[check], charge[check]), 3),
        "median_baseline_pp": round(
            float((log.charge[check] - log.charge[train].median()).abs().mean()), 3
        ),
    }
    return charge, metrics


if __name__ == "__main__":
    print(estimate(load())[1])
