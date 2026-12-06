# Numeric lookup

The package reads immutable data release `data/manifest.json` and one
`data/lookup/<LINZ_OBJECTID>.npz` file per lake. The manifest contains the
data version, full lake metadata, vertical-reference qualification,
EPSG:2193 CRS attributes and SHA-256 per NPZ. Each compressed NPZ contains:

| Key | Shape | Meaning |
| --- | --- | --- |
| `hs` | `(6, 12, 200, 200)` | Float32 significant wave height in metres; speed order 5, 10, 15, 20, 25, 30 m/s; direction-from order 0, 30, ..., 330 degrees true. |
| `calm` | `(200, 200)` | Assumed zero Hs on known wet cells, NaN elsewhere. |
| `x`, `y` | `(200,)` | EPSG:2193 cell centres, x west-to-east and y north-to-south. |

NaN is unknown or excluded, not automatically land. Each case can have a
different wet mask because SWAN removes isolated grid points. Numeric grids
are float32: the full-library test against stored SWAN text found a maximum
rounding difference below 0.00000024 m. Website overlays are original
palette3 PNGs; labelled preview PNGs are 256-colour copies for smaller
distribution, not the numeric data.

`predict(lake, times, wind_speed_ms, wind_from_degrees, data=...)` selects
the nearest case, with half-up rounding, wraps 360 degrees to zero and
rejects invalid input. Times must be timezone-aware and strictly increasing.
Speed below 2.5 m/s uses calm; speed above 30 m/s is rejected. Lake names
are matched exactly ignoring case; duplicate names require OBJECTID. A
`WaveForecast` contains input times, winds, data version, lake metadata,
coordinates, CRS and `hs_m` (time, y, x). No interpolation, time-varying
water level, wave growth, currents or wave period is included.

`write_netcdf` writes CF-style coordinates, CRS, input winds, reference-level
metadata, UTC time and missing values. Output is never overwritten. The CLI
expects CSV headers `time,wind_speed_ms,wind_from_degrees`, with ISO 8601
times including UTC offset. See [README](../README.md) for examples.

The lookup derives from 200 × 200 bed grids and stationary SWAN 40.91ABC
cases using GEN3 WESTH and seawater-density defaults. A converged numerical
case is not field validation. The 17 later-added lakes include very uncertain
levels or grid-relative offsets, especially Benmore and Aviemore. See
[DATA_ACCESS.md](DATA_ACCESS.md) and [SWAN_README.md](SWAN_README.md).
