# 14-day Hs benchmark

Measured on 7 December 2026 using the existing public Python API, local
`v1.0.0` lookup files and sequential processing on a Windows 11 machine
with an AMD Ryzen 9 7900 CPU. No parallel workers or model optimisation
were used.

## Workload and results

The schedule includes hours 0 through 47 hourly, then hours 48 through
336 every three hours: **145 time steps per lake**, including the day-14
endpoint. This produces **5,800 grids** for the **40 available lakes**,
each 200 by 200 float32 Hs values in metres.

| Operation | Measured time |
| --- | ---: |
| All-lake lookup, pass 1 | 1.36 seconds |
| All-lake lookup, pass 2 | 1.52 seconds |
| All-lake lookup, pass 3 | 1.58 seconds |
| Writing 40 compressed NetCDF files, one pass | 9.68 seconds |
| First-pass lookup plus writing | 11.04 seconds |

The 40 NetCDF files total **228,842,850 bytes (229 MB)**. The Hs arrays
alone would occupy **928,000,000 bytes (928 MB)** uncompressed; one lake's
Hs array occupies 23.2 MB. Process lakes sequentially to avoid retaining
all arrays in memory. Total process memory also includes lookup cubes,
NumPy temporary arrays and NetCDF buffers.

Each output file was read back and compared against the API's arrays,
including NaN masks, x/y coordinates, timestamps, data version and
reference-level metadata. Every comparison passed. Results also matched
between the three lookup passes.

## Interpretation and limitations

These are **synthetic benchmark grids, not an actual weather forecast**.
Each lake uses deterministic varied winds between 0 and 30 m/s, including
calm periods, seeded by its LINZ OBJECTID. NetCDF files store these input
winds and explicitly identify their synthetic origin.

Times exclude Python startup/imports, wind-input preparation, network calls,
initial lookup downloads and verification. The OS file cache was not
flushed, so pass 1 is not a guaranteed cold-start measurement. Export timing
includes file closure but does not force physical disk synchronisation.
Output size and speed depend on winds, machine, storage and concurrent load.

This is selection of existing stationary SWAN cases, not a new SWAN run
or a transient simulation. It is fast enough that forecast retrieval and
data delivery are likely to matter more than lookup generation, but their
latency has not been measured here. Keep lookup files locally for production
batch generation rather than repeatedly requesting the Pages manifest.

The website still requests seven-day Open-Meteo forecasts; this benchmark
does not change it to 14 days or implement Ripple. A real 14-day run needs
the matching wind series for each lake, in m/s with direction FROM true
north, and timezone-aware timestamps. Wind above 30 m/s remains an explicit
error; it is not extrapolated.

## Repeating the test

Install the package as documented in [README](../README.md), obtain the
release files locally, then run:

```powershell
python tools\benchmark_forecast.py --data build\pages\data --output build\benchmark-14day-new --repeats 3
```

The output directory must not exist. It contains `benchmark.json` with
per-lake timings and 40 `<OBJECTID>_synthetic.nc` files. Generated outputs
under `build/` are excluded from Git.
