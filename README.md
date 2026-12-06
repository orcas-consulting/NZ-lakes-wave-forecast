# New Zealand lake waves — experimental

This repository contains two related products: a static seven-day wind/wave
viewer and a Python library that maps a wind time series to significant wave
height (Hs) grids for 40 lake polygons. Both use the same precomputed SWAN
lookup data and lake IDs.

Release `v1.0.0` packages 40 lakes and 2,880 non-calm cases in approximately
373 MB of release assets; the assembled website occupies approximately
372 MB, below the 900 MB build guard. Raw source data are not in Git.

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
The older investigation and provenance are preserved in
[project history](docs/PROJECT_HISTORY.md).
