"""Benchmark 14-day numeric lookup and NetCDF export using synthetic winds."""

import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import platform
import statistics
from time import perf_counter

import netCDF4
import numpy as np

from nz_lake_waves import available_lakes, predict, write_netcdf


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True, help="Local release data directory")
    parser.add_argument("--output", type=Path, required=True, help="New benchmark output directory")
    parser.add_argument("--repeats", type=int, default=3, help="Number of complete lookup passes")
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be positive")
    lakes = available_lakes(args.data)
    if not lakes:
        raise ValueError("No lakes in the lookup manifest")
    args.output.mkdir(parents=True, exist_ok=False)
    offsets = list(range(48)) + list(range(48, 337, 3))
    assert len(offsets) == 145 and offsets[-1] == 336
    start = datetime(2026, 12, 7, tzinfo=timezone.utc)
    times = [start + timedelta(hours=hour) for hour in offsets]
    inputs = {}
    for lake in lakes:
        rng = np.random.default_rng(lake["objectid"])
        speeds = rng.uniform(0, 30, len(times))
        speeds[::24] = 0
        directions = rng.uniform(0, 360, len(times))
        inputs[lake["objectid"]] = (speeds, directions)
    report = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "platform": platform.platform(),
        "processor": platform.processor(),
        "numpy": np.__version__,
        "netcdf4": netCDF4.__version__,
        "data_directory": str(args.data.resolve()),
        "input_kind": "Deterministic synthetic winds, NOT an actual weather forecast",
        "method": "Sequential existing predict() and write_netcdf(); one lake held at a time",
        "timing_excludes": [
            "Python startup/imports", "forecast API/network",
            "initial data downloads", "input preparation", "output verification",
        ],
        "cache_note": "OS file cache is not flushed; first pass is not guaranteed cold",
        "lake_count": len(lakes),
        "time_steps_per_lake": len(times),
        "hour_offsets": offsets,
        "grid_shape_per_lake": [len(times), 200, 200],
        "total_grids": len(lakes) * len(times),
        "total_hs_values": len(lakes) * len(times) * 200 * 200,
        "hs_bytes_per_lake": len(times) * 200 * 200 * np.dtype("float32").itemsize,
        "hs_bytes_all_lakes": len(lakes) * len(times) * 200 * 200 * np.dtype("float32").itemsize,
        "lookup_passes_seconds": [],
        "lakes": [],
    }
    expected_hashes = {}
    for iteration in range(args.repeats):
        lookup_total = 0
        for lake in lakes:
            ident = lake["objectid"]
            speeds, directions = inputs[ident]
            tick = perf_counter()
            forecast = predict(ident, times, speeds, directions, data=args.data)
            lookup_seconds = perf_counter() - tick
            lookup_total += lookup_seconds
            assert forecast.hs_m.shape == (145, 200, 200)
            assert forecast.hs_m.dtype == np.float32
            digest = hashlib.sha256(forecast.hs_m.tobytes()).hexdigest()
            if iteration == 0:
                expected_hashes[ident] = digest
                path = args.output / f"{ident}_synthetic.nc"
                tick = perf_counter()
                write_netcdf(forecast, path)
                with netCDF4.Dataset(str(path), "a") as ds:
                    ds.benchmark_input = report["input_kind"]
                write_seconds = perf_counter() - tick
                report["lakes"].append({
                    "objectid": ident,
                    "name": lake["name"],
                    "data_version": forecast.data_version,
                    "lookup_seconds": lookup_seconds,
                    "netcdf_write_seconds": write_seconds,
                    "netcdf_bytes": path.stat().st_size,
                    "output_file": path.name,
                    "grid_sha256": digest,
                })
                print(f"{ident}: lookup {lookup_seconds:.3f}s, NetCDF {write_seconds:.3f}s", flush=True)
            elif digest != expected_hashes[ident]:
                raise ValueError(f"Lookup changed between passes for {ident}")
            del forecast
        report["lookup_passes_seconds"].append(lookup_total)
        print(f"Lookup pass {iteration + 1}: {lookup_total:.3f}s", flush=True)
    tick = perf_counter()
    for entry in report["lakes"]:
        ident = entry["objectid"]
        speeds, directions = inputs[ident]
        expected = predict(ident, times, speeds, directions, data=args.data)
        with netCDF4.Dataset(str(args.output / entry["output_file"])) as ds:
            actual = ds["significant_wave_height"][:].filled(np.nan)
            if not np.array_equal(actual, expected.hs_m, equal_nan=True):
                raise ValueError(f"NetCDF values or masks differ for {ident}")
            if not np.array_equal(ds["x"][:], expected.x) or not np.array_equal(ds["y"][:], expected.y):
                raise ValueError(f"NetCDF coordinates differ for {ident}")
            if not np.array_equal(ds["time"][:], [time.timestamp() for time in times]):
                raise ValueError(f"NetCDF times differ for {ident}")
            if ds.data_version != expected.data_version or json.loads(ds.reference_level) != expected.lake["reference_level"]:
                raise ValueError(f"NetCDF provenance differs for {ident}")
        del actual, expected
    report["verification_seconds"] = perf_counter() - tick
    report["all_outputs_verified"] = True
    report["netcdf_write_total_seconds"] = sum(entry["netcdf_write_seconds"] for entry in report["lakes"])
    report["first_pass_lookup_plus_write_seconds"] = (
        report["lookup_passes_seconds"][0] + report["netcdf_write_total_seconds"]
    )
    report["median_lookup_seconds"] = statistics.median(report["lookup_passes_seconds"])
    report["netcdf_total_bytes"] = sum(entry["netcdf_bytes"] for entry in report["lakes"])
    report["lookup_seconds_per_lake_median"] = statistics.median(entry["lookup_seconds"] for entry in report["lakes"])
    (args.output / "benchmark.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: report[key] for key in (
        "lake_count", "total_grids", "lookup_passes_seconds", "netcdf_write_total_seconds",
        "first_pass_lookup_plus_write_seconds", "netcdf_total_bytes", "all_outputs_verified",
    )}, indent=2), flush=True)


if __name__ == "__main__":
    main()
