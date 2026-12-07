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
| `tp` | `(6, 12, 200, 200)` | Optional float32 smoothed spectral peak period in seconds, SWAN `TPS`, using the same case order as `hs`. NaN for zero waves or unavailable cells. |

NaN is unknown or excluded, not automatically land. Each case can have a
different wet mask because SWAN removes isolated grid points. Numeric grids
are float32: the full-library test against stored SWAN text found a maximum
rounding difference below 0.00000024 m. Website overlays use palette4 PNGs
with a fixed 0-3 m scale and square-root colour mapping; labelled preview
PNGs are 256-colour copies for smaller distribution, not the numeric data.
Values over 3 m use the top colour but remain unchanged in numeric grids.

`predict(lake, times, wind_speed_ms, wind_from_degrees, data=...)` selects
the nearest case, with half-up rounding, wraps 360 degrees to zero and
rejects invalid input. Times must be timezone-aware and strictly increasing.
Speed below 2.5 m/s uses calm; speed above 30 m/s is rejected. Lake names
are matched exactly ignoring case; duplicate names require OBJECTID. A
`WaveForecast` contains input times, winds, data version, lake metadata,
coordinates, CRS and `hs_m` (time, y, x). No interpolation, time-varying
water level, transient wave growth or currents are included.

Pass `include_tp=True` to also populate `WaveForecast.tp_s`, with the same
shape and wind-case selection as `hs_m`. This requires a release containing
the `tp` cube and per-lake `period_quantity="TPS"`; older Hs-only releases
raise an explicit error. Without the flag, `tp_s` is `None` and existing Hs
behaviour is unchanged. Calm has no spectral peak, so its Tp is NaN, not zero.

The chosen definition is SWAN **TPS**, the smoothed relative peak period:
parabolic fitting around the largest spectral bin using two bins on each
side (SWAN 40.91ABC user manual, output quantities section). These no-current
simulations have identical relative and absolute frequencies. TPS is not a
mean period or a period inferred from Hs. The original runs saved no spectra
or period, so separate real solver reruns are necessary. Each accepted rerun
must pass convergence/depth checks and reproduce the original Hs and depth
exactly. The period release includes `data/period_provenance.json` with
source, solver and period-file SHA-256 hashes and numerical quality records.
SWAN may return its -9 TPS exception on a positive-Hs cell. These reported
unavailable values become NaN, with `unavailable_tp_cells` counts in case
status, batch output and provenance; Tp and Hs masks need not be identical.
For example, Taupo `u05_d030` has two such cells with Hs about 0.008 m.
Their periods are not interpolated or inferred. Zero TPS on positive-Hs
cells, nonfinite output and other negative values are rejected.

The completed v1.2.0 library has 111,326 unavailable Tp **case-cell entries**
out of 46,031,422 positive-Hs entries (about 0.24%); these are not distinct
geographic cells. The largest per-case missing fraction is about 7.9% for
Lake Rototoa, LINZ 1850, 5 m/s wind from 90 degrees. Preserve these masks.
Stored TPS values span approximately 0.5326-21.7 seconds; these are model
outputs, not an observationally validated period range.

`write_netcdf` writes CF-style coordinates, CRS, input winds, reference-level
metadata, UTC time and missing values. Output is never overwritten. The CLI
expects CSV headers `time,wind_speed_ms,wind_from_degrees`, with ISO 8601
times including UTC offset. See [README](../README.md) for examples.
With Tp requested, NetCDF also contains `peak_wave_period(time,y,x)`,
units `s`, `swan_quantity="TPS"`, and the same CRS. Add `--include-tp` to
the CLI. The website remains Hs-only.

The lookup derives from 200 × 200 bed grids and stationary SWAN 40.91ABC
cases using GEN3 WESTH and seawater-density defaults. A converged numerical
case is not field validation. The 17 later-added lakes include very uncertain
levels or grid-relative offsets, especially Benmore and Aviemore. See
[DATA_ACCESS.md](DATA_ACCESS.md) and [SWAN_README.md](SWAN_README.md).
