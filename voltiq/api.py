"""Serve precomputed trip analytics and an adjustable range scenario."""

import json

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from voltiq.ingest import ROOT
from voltiq.range_estimate import remaining_km
from voltiq.snapshot import BUNDLE

app = FastAPI(title="Volt IQ", version="1.0.0")
app.add_middleware(GZipMiddleware, minimum_size=1024)
data = json.loads(BUNDLE.read_text(encoding="utf-8"))
drives = data.pop("frames")


@app.get("/api/summary")
def summary():
    """Trip summaries, charging intervals, quality audit and test errors."""
    return data


@app.get("/api/drives/{trip}")
def drive(trip: str):
    """Time-ordered measurements and estimates for local playback."""
    key = trip.upper()
    if key not in drives:
        raise HTTPException(status_code=404, detail="Unknown trip")
    return {
        "trip": key,
        "columns": data["columns"],
        "frames": drives[key],
        "source": data["source"],
    }


@app.get("/api/range")
def scenario(
    charge: float = Query(ge=0, le=100),
    efficiency: float = Query(gt=0, le=10000),
    capacity: float = Query(20, gt=0, le=500),
    reserve: float = Query(10, ge=0, le=100),
):
    """Estimate kilometres at a fixed Wh/km, assuming a usable capacity in kWh."""
    return {"km": remaining_km(charge, capacity, efficiency, reserve)}


app.mount("/assets", StaticFiles(directory=ROOT / "web"), name="assets")


@app.get("/", include_in_schema=False)
def dashboard():
    return FileResponse(ROOT / "web" / "index.html")
