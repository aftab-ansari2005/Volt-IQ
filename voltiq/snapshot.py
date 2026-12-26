"""Export a reproducible, browser-sized replay without distributing raw archives."""

import json

import pandas as pd

from voltiq.charge import estimate
from voltiq.events import flags
from voltiq.explore import load, profiles, seasonal
from voltiq.ingest import CACHE, ROOT
from voltiq.range_estimate import trailing_rate
from voltiq.sessions import sessions

BUNDLE = ROOT / "data" / "replay.json"
COLUMNS = ["sec", "speed", "charge", "predicted", "kw", "volts", "pack", "recent", "plug"]


def records(table):
    return json.loads(table.to_json(orient="records", double_precision=3))


def replay(log, events):
    # Keep event timestamps, both charging edges and the final observation on each drive.
    keep = (log.sec % 5 == 0) | log.index.isin(events.index) | log.trip.ne(log.trip.shift(-1))
    keep |= log.plug.ne(log.plug.shift()) | log.plug.ne(log.plug.shift(-1))
    frames = {}
    for trip, drive in log.loc[keep].groupby("trip"):
        frames[trip] = json.loads(drive[COLUMNS].to_json(orient="values", double_precision=2))
    return frames


def export():
    log = load()
    excluded = pd.read_csv(CACHE / "excluded.csv")
    log["predicted"], metrics = estimate(log)
    log["recent"] = trailing_rate(log)
    log["kw"] = log.watts / 1000
    events, cutoff = flags(log)
    trips = profiles(log)
    summary = seasonal(trips).reset_index()
    snapshot = {
        "source": "Steinstraeter, Buberger & Trifonov (2020). Battery and Heating Data in Real Driving Cycles. https://doi.org/10.21227/6JR9-5235 | CC BY 4.0 https://creativecommons.org/licenses/by/4.0/ | Resampled, filtered and modelled by Volt IQ.",
        "trips": records(trips),
        "seasons": records(summary),
        "excluded": records(excluded),
        "metrics": metrics,
        "sessions": records(sessions(log)),
        "threshold": cutoff,
        "events": records(events.sort_values("extra_v", ascending=False)),
        "columns": COLUMNS,
        "frames": replay(log, events),
    }
    BUNDLE.parent.mkdir(exist_ok=True)
    with BUNDLE.open("w", encoding="utf-8", newline="\n") as out:
        for line in (
            json.dumps(snapshot, allow_nan=False, separators=(",", ":"))
            .replace("],[", "],\n[")
            .splitlines()
        ):
            out.write(line + "\n")
    print(metrics)
    print(f"{len(events)} events, {len(trips)} trips, {log.samples.sum():,} samples retained")


if __name__ == "__main__":
    export()
