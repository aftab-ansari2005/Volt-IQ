# Volt IQ

A Python lab for exploring energy use on real BMW i3 drives. Rebuild the one-second telemetry table from 70 original trip logs with Python 3.12.

```sh
python -m pip install -r requirements.txt
python -m voltiq.ingest
```

## Data and rights

Code © 2026 Aftab Ansari, [MIT](LICENSE). This project was developed with AI assistance.

The telemetry and derived data are separately attributed to Matthias Steinstraeter, Johannes Buberger and Dimitar Trifonov, [Battery and Heating Data in Real Driving Cycles](https://doi.org/10.21227/6JR9-5235), IEEE DataPort (2020), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [Kaggle mirror](https://www.kaggle.com/datasets/atechnohazard/battery-and-heating-data-in-real-driving-cycles) supplies the source archive. Volt IQ selects signals, filters missing charge readings, resamples and aggregates the measurements, and adds derived estimates. The authors do not endorse this project.
