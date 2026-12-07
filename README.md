# New Zealand lake waves — experimental

This repository contains two related products: a static seven-day wind/wave
viewer and a Python library that maps a wind time series to significant wave
height (Hs) and optional peak-period (Tp) grids for 40 lake polygons. Both use
the same precomputed SWAN lookup data and lake IDs.

Release `v1.2.0` packages 40 lakes and 2,880 non-calm Hs/Tp cases in approximately
467 MB of release assets; the assembled website occupies approximately
466 MB, below the 900 MB build guard. Raw source data are not in Git.

**Not for boating or safety decisions.** Results have not been validated
against wave observations. They assume uniform steady winds and fixed,
often uncertain lake levels. Missing grid cells are not necessarily land.
Calm below 2.5 m/s is an assumed zero-wave field, not a SWAN simulation.
This is not a transient wave model.

## Website

The website URL is
https://orcas-consulting.github.io/NZ-lakes-wave-forecast/ . The viewer uses
Open-Meteo's free non-commercial API temporarily; Ripple forecast
integration is future work and its interface is not yet known. OpenStreetMap
basemap and Open-Meteo require internet. See [deployment](docs/DEPLOYMENT.md)
and [sources](site/sources.html).

The wind timeline shows speeds in km/h and weekdays in New Zealand local
time. Case selection still uses the original wind speeds in m/s. On phones,
tap **Show wind chart** to expand the timeline or **Hide wind chart** to
give the map more room.

Wave colours use a fixed 0-3 m scale with 0.25 m ticks and extra detail at
low heights. Values above 3 m use the top colour; numeric grids are not clipped.
The timeline also shows the maximum available smoothed peak period (Tp) in
seconds across the lake for the selected wind case. Calm has no defined Tp.
Some SWAN cells have no Tp even where Hs exists; the banner flags such cases,
and the maximum of available cells may be lower than the unknown true maximum.

For the original research workspace's local preview, keep its server running
and refresh its generated page after each website change:

```powershell
python tools\sync_preview.py --workspace ..
```

This uses the same interface and direct Open-Meteo request as the website,
with local paths for its existing data and Leaflet assets. The sync reads and
verifies `build\release-v1.2\site-data.zip`; use `--site-data` to supply that
pinned archive from another location. Reload
`/swan_viewer.html` in the local preview after synchronising.

## Python model

Install Python 3.10+ and from this repository run:

```powershell
python -m pip install -e .
nz-lake-waves lakes
nz-lake-waves predict --lake 60683 --wind examples\wind.csv --output waves.nc
```

By default the package fetches the published `data/manifest.json` and one
compressed lake file from the Pages URL; files are verified by SHA-256 and
cached under `~/.cache/nz_lake_waves/`. For offline use extract both release
ZIPs, keeping the `data` folder, and pass `--data path\to\data`. A private
release requires appropriate GitHub access for its initial download. Errors
are explicit and existing output files are not overwritten.

```python
from datetime import datetime, timezone
from nz_lake_waves import predict, write_netcdf

waves = predict(
    60683,
    [datetime(2026, 12, 1, tzinfo=timezone.utc)],
    [10.0],  # m/s at 10 m above the lake
    [270.0],  # direction FROM true north, clockwise
)
print(waves.hs_m.shape)  # (time, 200, 200), metres; NaN means unavailable
write_netcdf(waves, "waves.nc")
```

### Peak wave period (Tp)

The numeric API supports `include_tp=True` and the CLI supports
`--include-tp`. With a Tp-enabled data release, `waves.tp_s` contains
200 by 200 smoothed spectral peak-period grids in seconds (SWAN `TPS`).
NetCDF adds `peak_wave_period`; calm and unavailable cells are masked.
SWAN can leave Tp unavailable even where Hs is present; these cells remain
missing rather than receiving an estimated period.
The website does not display Tp.

**Data availability:** `v1.2.0` includes TPS for all 2,880 cases and 40 lakes.
The default published data endpoint supports Tp. The older `v1.0.0` and
colour-only `v1.1.0` data are Hs-only and explicitly reject a Tp request.

For example, using the default published data:

```powershell
nz-lake-waves predict --lake 60683 --wind examples\wind.csv --output waves_with_tp.nc --include-tp
```

Or add `include_tp=True` to the Python call above and read `waves.tp_s`.
For offline use extract both v1.2.0 ZIPs and add `--data extracted\data`
or `data=r"extracted\data"`.
See [regeneration](docs/REGENERATION.md) for the solver rerun procedure.

Names must match exactly, case-insensitively; ambiguous names are rejected.
Prefer the LINZ OBJECTID listed by `nz-lake-waves lakes`. Times must be
timezone-aware and strictly increasing. Speeds must be 0–30 m/s and direction
0–360 degrees. The nearest 5 m/s and 30-degree case is selected using
half-up rounding and 360 wraps to 0; there is no interpolation. Wind speeds
above 30 m/s or missing inputs are errors, not extrapolated. Output NetCDF
has time, x and y coordinates, EPSG:2193 CRS, wind and level metadata;
y runs north to south. It records the data release version.

Full details: [model and data format](docs/MODEL.md),
[regeneration](docs/REGENERATION.md), [deployment](docs/DEPLOYMENT.md),
[data access](docs/DATA_ACCESS.md), and [agent handoff](AGENTS.md).
The [14-day speed benchmark](docs/PERFORMANCE.md) covers batch grid generation
and compressed NetCDF export for all 40 available lakes.
The older investigation and provenance are preserved in
[project history](docs/PROJECT_HISTORY.md).
