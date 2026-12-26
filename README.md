# Volt IQ

Replay **70 BMW i3 drives**, compare energy use across seasons and inspect battery behaviour under load. Volt IQ converts 1,094,793 ten-hertz readings into a one-second time series and an interactive dashboard.

![Volt IQ drive explorer showing speed, battery estimates and adjustable range](docs/drive.png)

## Try it locally

Use Python 3.12 from the repository root. The dashboard ships with a processed snapshot. No database server, account or raw data download is needed to explore it.

```sh
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS or Linux
# source .venv/bin/activate

python -m pip install -r requirements.txt
python -m uvicorn voltiq.api:app --host 127.0.0.1 --port 8000
```

Open [the dashboard](http://127.0.0.1:8000) or [the API documentation](http://127.0.0.1:8000/docs). For a portable copy, run `python -m voltiq.offline` and open `local/Volt-IQ.html` in a browser.

### Three things to try

1. In **Drive explorer**, choose A11 and switch the chart to Battery charge. Compare the recorded and predicted values. Change the reserve and watch the range estimate.
2. In **Trip analysis**, filter to winter, sort by consumption and download the filtered CSV.
3. In **Battery checks**, select the largest voltage event to jump directly to the timestamp in B38. Review B09 to see why excluding frozen readings matters.

## Findings

| Measure | Result |
| --- | --- |
| Drives used for training / evaluation | 56 / 14 |
| Recorded charge values in the test set | 23,692 one-second observations |
| Charge mean absolute error | 2.97 percentage points |
| Training-median baseline error | 13.07 percentage points |
| Distance-weighted energy use | 133.24 Wh/km in summer and 187.27 Wh/km in winter |
| Sustained stationary charging intervals | 2 |
| Unusual voltage drops flagged | 41 |

Winter drives used about 41% more energy per kilometre in these recordings. Differences in routes, speed, heating and other conditions could explain part of the gap. The dataset covers one passenger vehicle in one region. These results cannot establish causation or predict commercial fleet performance.

## How it works

- **Ingestion** checks the archive digest and 10 Hz cadence. It integrates current × voltage with the recorded sign convention. A positive output denotes discharge. Partial seconds retain their original sample count.
- **Quality checks** exclude at least 30 seconds of unchanged voltage and current while charge is missing. This removes 26,555 raw readings across B09, B28 and B34. In B09 alone, including the repeated signal would add about 20.62 kWh of apparent charging. The retained intervals can be incomplete.
- **SQL analysis** uses DuckDB over Parquet. Driving energy excludes stationary input above 3 kW sustained for 30 seconds. Regeneration while moving reduces net consumption.
- **Charge estimation** uses second-degree ridge regression on voltage, current, pack temperature and trailing voltage/current averages over 15 and 90 seconds. A season-stratified split reserves whole drives for testing. Recorded charge comes from the vehicle's battery management system. It is an estimate itself.
- **Voltage events** use robust regression on load steps of at least 25 A and their interaction with pack temperature. The threshold is the 99.5th percentile of training residuals. These are inspection cues, not confirmed faults or measures of battery ageing.
- **Range scenarios** divide estimated energy above a chosen reserve by recent Wh/km. Estimates require positive net consumption and at least 500 m within the last five minutes, with no charging in that window. The default 20 kWh is an adjustable assumption. This calculation has no measured range target for validation.
- **Playback** uses five-second samples plus event, endpoint and charging transition frames. All predictions are precomputed. This is recorded telemetry for exploration and should not be used for vehicle control.

## Reproduce the analysis

```sh
python -m voltiq.ingest
python -m voltiq.explore
python -m voltiq.charge
python -m voltiq.events
python -m voltiq.sessions
python -m voltiq.snapshot
```

The first step downloads a pinned archive. If the mirror requires an interactive download, save the original ZIP as `local/trips.zip`. The ingestion step verifies its SHA-256. Intermediate files stay under `local/`. The final step rebuilds `data/replay.json`. Restart the API or rebuild the offline copy after changing the snapshot.

## Tests

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m ruff check voltiq tests
```

## Data and rights

Code © 2026 Aftab Ansari, [MIT](LICENSE). This project was developed with AI assistance.

The telemetry and derived data are separately attributed to Matthias Steinstraeter, Johannes Buberger and Dimitar Trifonov, [Battery and Heating Data in Real Driving Cycles](https://doi.org/10.21227/6JR9-5235), IEEE DataPort (2020), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [Kaggle mirror](https://www.kaggle.com/datasets/atechnohazard/battery-and-heating-data-in-real-driving-cycles) supplies the source archive. Volt IQ selects signals, filters missing charge readings, resamples and aggregates the measurements, and adds derived estimates. The authors do not endorse this project.
