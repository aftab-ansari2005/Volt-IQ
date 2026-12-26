"""Build a one-second driving log from the original 10 Hz archive."""

import hashlib
import re
import shutil
import urllib.request
import zipfile
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "local"
ARCHIVE = CACHE / "trips.zip"
LOG = CACHE / "seconds.parquet"
URL = (
    "https://www.kaggle.com/api/v1/datasets/download/"
    "atechnohazard/battery-and-heating-data-in-real-driving-cycles"
)
SHA256 = "fb59fa697344794321319c7e9d73968d563ee78500f2b173d445f78ff3cc40f5"
FIELDS = {
    "Time": "clock",
    "Velocity": "speed",
    "Battery Current": "amps",
    "Battery Voltage": "volts",
    "Battery Temperature": "pack",
    "Ambient Temperature": "outside",
    "SoC": "charge",
    "Throttle": "pedal",
}


def source():
    CACHE.mkdir(exist_ok=True)
    draft = ARCHIVE.with_suffix(".part")
    path = ARCHIVE if ARCHIVE.exists() else draft
    if path == draft:
        with (
            urllib.request.urlopen(URL, timeout=120) as response,
            draft.open("wb") as out,
        ):
            shutil.copyfileobj(response, out)
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != SHA256:
            raise ValueError(
                "Archive does not match the pinned dataset. Check local/trips.zip."
            )
    if path == draft:
        draft.replace(ARCHIVE)
    return ARCHIVE


def simplify(name):
    return name.partition("[")[0].strip()


def resample(raw, trip):
    if raw.empty or not np.allclose(np.diff(raw.clock), 0.1):
        raise ValueError(f"{trip} expects consecutive 10 Hz samples")
    data = raw.copy()
    data["charge"] = data.charge.where(data.charge.gt(0) & data.charge.le(100))
    if not np.isfinite(data.drop(columns="charge")).all().all():
        raise ValueError(f"{trip} has missing sensor data")
    data["watts"] = -data.amps * data.volts
    data["returned"] = (-data.watts).clip(lower=0)
    data["moving"] = data.speed.abs() > 0.5
    buckets = data.groupby(np.arange(len(data)) // 10)
    seconds = buckets[
        ["speed", "volts", "amps", "pack", "outside", "pedal", "charge", "watts"]
    ].mean()
    seconds["samples"] = buckets.size()
    seconds["meters"] = buckets.speed.sum() / 36
    seconds["wh"] = buckets.watts.sum() / 36000
    seconds["in_wh"] = buckets.returned.sum() / 36000
    seconds["parked"] = ~buckets.moving.any()
    seconds["trip"] = trip
    seconds["season"] = "Summer" if trip.startswith("A") else "Winter"
    return seconds.rename_axis("sec").reset_index()


def read_trips(path):
    with zipfile.ZipFile(path) as z:
        for name in sorted(z.namelist()):
            match = re.fullmatch(r"Trip([AB][0-9]{2})\.csv", name)
            if match:
                with z.open(name) as f:
                    df = pd.read_csv(
                        f,
                        sep=";",
                        encoding="latin1",
                        usecols=lambda col: simplify(col) in FIELDS,
                    )
                yield resample(df.rename(columns=lambda col: FIELDS[simplify(col)]), match[1])


def build():
    data = pd.concat(read_trips(source()), ignore_index=True)
    if data.trip.nunique() != 70:
        raise ValueError("Expected all 70 drives")
    with duckdb.connect() as db:
        db.from_df(data).write_parquet(str(LOG), compression="zstd")
    print(
        f"{data.samples.sum():,} samples across {data.trip.nunique()} trips → {len(data):,} seconds"
    )
    return data


if __name__ == "__main__":
    build()
