"""Inspect the drive logs with DuckDB and compare seasonal energy intensity."""

import duckdb

from voltiq.ingest import CACHE, LOG, build


def load():
    if not LOG.exists():
        build()
    with duckdb.connect() as db:
        rows = db.read_parquet(str(LOG)).order("trip, sec").df()
    # Isolate sustained power into a stationary pack, excluding short braking events.
    incoming = rows.parked & (rows.watts < -3000)
    boundary = incoming.ne(incoming.shift()) | rows.trip.ne(rows.trip.shift())
    runs = boundary.cumsum()
    rows["plug"] = incoming & rows.samples.groupby(runs).transform("sum").ge(300)
    return rows


def profiles(rows):
    with duckdb.connect() as db:
        db.register("readings", rows)
        return db.sql("""
            SELECT trip, season, sum(samples)::INTEGER AS samples,
              round(sum(samples)/600,2) AS minutes,
              round(sum(meters)/1000,3) AS km,
              round(sum(wh) FILTER (WHERE NOT plug)/1000,3) AS kwh,
              round(1000*sum(wh) FILTER (WHERE NOT plug)/nullif(sum(meters),0),1) AS wh_km,
              round(avg(outside),1) AS ambient,
              round(max(pack),1) AS peak_c,
              round(max(speed),1) AS top_speed,
              round(sum(in_wh) FILTER (WHERE NOT parked)/1000,3) AS moving_in_kwh,
              count(*) FILTER (WHERE charge IS NULL) AS missing_seconds
            FROM readings GROUP BY trip,season ORDER BY trip
        """).df()


def seasonal(trips):
    result = trips.groupby("season").agg(
        drives=("trip", "size"),
        km=("km", "sum"),
        kwh=("kwh", "sum"),
        median_wh_km=("wh_km", "median"),
        missing_seconds=("missing_seconds", "sum"),
    )
    result["weighted_wh_km"] = 1000 * result.kwh / result.km
    return result.round(2)


if __name__ == "__main__":
    trips = profiles(load())
    trips.to_csv(CACHE / "drive_summary.csv", index=False)
    print(seasonal(trips).to_string())
