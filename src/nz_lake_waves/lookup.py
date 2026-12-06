"""Look up stationary wave fields for a series of uniform lake winds."""

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import tempfile
from urllib.parse import urljoin
from urllib.request import urlopen

import netCDF4
import numpy as np

DEFAULT_DATA = "https://orcas-consulting.github.io/NZ-lakes-wave-forecast/data/"
SPEEDS = (5, 10, 15, 20, 25, 30)
DIRECTIONS = tuple(range(0, 360, 30))


@dataclass
class WaveForecast:
    lake: dict
    data_version: str
    times: tuple
    wind_speed_ms: np.ndarray
    wind_from_degrees: np.ndarray
    hs_m: np.ndarray
    x: np.ndarray
    y: np.ndarray
    crs: dict
    tp_s: np.ndarray | None = None


def _read_manifest(data):
    source = str(data)
    if source.startswith(("https://", "http://")):
        with urlopen(urljoin(source.rstrip("/") + "/", "manifest.json"), timeout=30) as response:
            manifest = json.load(response)
    else:
        manifest = json.loads((Path(data) / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("schema_version") != 1 or not isinstance(manifest.get("lakes"), list):
        raise ValueError("Unsupported or invalid lookup manifest")
    return manifest


def available_lakes(data=DEFAULT_DATA):
    """Return lake metadata; use OBJECTID to distinguish duplicate names."""
    return _read_manifest(data)["lakes"]


def _lake(lakes, name):
    if isinstance(name, int) or (isinstance(name, str) and name.isdecimal()):
        matches = [lake for lake in lakes if lake["objectid"] == int(name)]
    elif isinstance(name, str):
        matches = [lake for lake in lakes if lake["name"].casefold() == name.strip().casefold()]
    else:
        raise ValueError("Lake must be a name or LINZ OBJECTID")
    if len(matches) != 1:
        raise ValueError(f"Lake {name!r} is missing or ambiguous; use its LINZ OBJECTID")
    return matches[0]


def _file(data, lake, cache):
    expected = lake["lookup_sha256"]
    filename = f"{lake['objectid']}.npz"
    source = str(data)
    if source.startswith(("https://", "http://")):
        cache = Path(cache) if cache else Path.home() / ".cache" / "nz_lake_waves"
        cache.mkdir(parents=True, exist_ok=True)
        path = cache / f"{lake['objectid']}-{expected}.npz"
        if not path.exists():
            url = urljoin(source.rstrip("/") + "/", "lookup/" + filename)
            with urlopen(url, timeout=120) as response:
                content = response.read()
            if hashlib.sha256(content).hexdigest() != expected:
                raise ValueError(f"Checksum mismatch for {url}")
            with tempfile.NamedTemporaryFile(dir=cache, delete=False) as out:
                temporary = Path(out.name)
                out.write(content)
            try:
                os.replace(temporary, path)
            finally:
                if temporary.exists():
                    temporary.unlink()
    else:
        path = Path(data) / "lookup" / filename
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Checksum mismatch for {path}")
    return path


def predict(lake, times, wind_speed_ms, wind_from_degrees, *, data=DEFAULT_DATA, cache=None, include_tp=False):
    """Return Hs grids for timezone-aware times and uniform 10 m winds.

    Direction is wind FROM true north, clockwise. Missing inputs and speeds
    above 30 m/s raise ValueError; no interpolation is performed.
    include_tp requests SWAN TPS smoothed peak period in seconds. It is
    undefined (NaN) for calm; older Hs-only releases cannot supply periods.
    """
    times = tuple(times)
    speeds = np.asarray(wind_speed_ms, dtype=float)
    directions = np.asarray(wind_from_degrees, dtype=float)
    if not times or speeds.shape != (len(times),) or directions.shape != (len(times),):
        raise ValueError("Times, speeds and directions must be nonempty and have equal lengths")
    if any(not isinstance(t, datetime) or t.tzinfo is None or t.utcoffset() is None for t in times):
        raise ValueError("Every time must be a timezone-aware datetime")
    instants = [t.astimezone(timezone.utc) for t in times]
    if any(a >= b for a, b in zip(instants, instants[1:])):
        raise ValueError("Times must be strictly increasing")
    if not np.isfinite(speeds).all() or np.any((speeds < 0) | (speeds > 30)):
        raise ValueError("Wind speeds must be finite and between 0 and 30 m/s")
    if not np.isfinite(directions).all() or np.any((directions < 0) | (directions > 360)):
        raise ValueError("Wind-from directions must be finite and between 0 and 360 degrees")
    manifest = _read_manifest(data)
    info = _lake(manifest["lakes"], lake)
    if include_tp and info.get("period_quantity") != "TPS":
        raise ValueError("This data release has no SWAN TPS peak-period lookup for this lake")
    with np.load(_file(data, info, cache), allow_pickle=False) as archive:
        cube = archive["hs"]
        calm = archive["calm"]
        x, y = archive["x"], archive["y"]
        if include_tp and "tp" not in archive:
            raise ValueError("Peak-period metadata is present but the Tp array is missing")
        tp_cube = archive["tp"] if include_tp else None
    if cube.shape != (6, 12, 200, 200) or calm.shape != (200, 200) or x.shape != (200,) or y.shape != (200,):
        raise ValueError("Invalid lookup array dimensions")
    if tp_cube is not None and tp_cube.shape != cube.shape:
        raise ValueError("Invalid peak-period lookup array dimensions")
    output = np.empty((len(times), 200, 200), dtype=np.float32)
    periods = np.full(output.shape, np.nan, dtype=np.float32) if include_tp else None
    for i, (speed, direction) in enumerate(zip(speeds, directions)):
        rounded_speed = 5 * math.floor(speed / 5 + 0.5)
        rounded_direction = (30 * math.floor(direction / 30 + 0.5)) % 360
        output[i] = calm if rounded_speed == 0 else cube[SPEEDS.index(rounded_speed), DIRECTIONS.index(rounded_direction)]
        if rounded_speed != 0 and periods is not None and tp_cube is not None:
            periods[i] = tp_cube[SPEEDS.index(rounded_speed), DIRECTIONS.index(rounded_direction)]
    return WaveForecast(info, manifest["data_version"], times, speeds, directions, output, x, y,
                        manifest["crs"], periods)


def write_netcdf(forecast, path):
    """Write an EPSG:2193, north-to-south Hs time series without overwrite."""
    path = Path(path)
    with netCDF4.Dataset(str(path), "w", clobber=False) as ds:
        ds.createDimension("time", len(forecast.times))
        ds.createDimension("y", 200)
        ds.createDimension("x", 200)
        time = ds.createVariable("time", "f8", ("time",))
        time.units = "seconds since 1970-01-01 00:00:00 UTC"
        time.calendar = "standard"
        time[:] = [t.timestamp() for t in forecast.times]
        for name, values, units in (("x", forecast.x, "m"), ("y", forecast.y, "m")):
            var = ds.createVariable(name, "f8", (name,))
            var.units = units
            var.standard_name = "projection_x_coordinate" if name == "x" else "projection_y_coordinate"
            var[:] = values
        crs = ds.createVariable("crs", "i4")
        crs.setncatts(forecast.crs)
        hs = ds.createVariable("significant_wave_height", "f4", ("time", "y", "x"), zlib=True, fill_value=np.float32(-9999))
        hs.units = "m"
        hs.grid_mapping = "crs"
        hs[:] = np.ma.masked_invalid(forecast.hs_m)
        if forecast.tp_s is not None:
            tp = ds.createVariable("peak_wave_period", "f4", ("time", "y", "x"),
                                   zlib=True, fill_value=np.float32(-9999))
            tp.units = "s"
            tp.long_name = "Smoothed relative spectral peak wave period (SWAN TPS)"
            tp.grid_mapping = "crs"
            tp.swan_quantity = "TPS"
            tp.comment = ("No currents are modelled; undefined for zero waves and unavailable cells. "
                          "SWAN TPS exception cells remain missing even when Hs is available.")
            tp[:] = np.ma.masked_invalid(forecast.tp_s)
        for name, values, units in (("wind_speed", forecast.wind_speed_ms, "m s-1"),
                                    ("wind_from_direction", forecast.wind_from_degrees, "degrees")):
            var = ds.createVariable(name, "f4", ("time",))
            var.units = units
            var[:] = values
        ds.title = f"Experimental stationary wave lookup: {forecast.lake['name']}"
        ds.lake_objectid = forecast.lake["objectid"]
        ds.data_version = forecast.data_version
        ds.reference_level = json.dumps(forecast.lake["reference_level"], ensure_ascii=False)
        ds.warning = "Not validated; not for boating or safety decisions. Missing cells are not necessarily land."
        ds.method = "Nearest stationary SWAN wind case; wind below 2.5 m/s uses assumed calm."
