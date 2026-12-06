# Agent handoff

This repository contains an experimental NZ lake-wave viewer and Python
lookup package. Read [README.md](README.md), [docs/MODEL.md](docs/MODEL.md),
[docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) and
[docs/REGENERATION.md](docs/REGENERATION.md) before changing it. The complete
earlier research, exact sources, model assumptions and access barriers are in
[docs/PROJECT_HISTORY.md](docs/PROJECT_HISTORY.md) and
[docs/DATA_ACCESS.md](docs/DATA_ACCESS.md). Maintain this handoff as the
project changes.

- `src/nz_lake_waves/`: numeric Hs lookup and NetCDF export.
- `site/`: static Leaflet viewer; Open-Meteo is a temporary non-commercial
  wind source. Ripple integration is desired later but no interface has been
  supplied. Never put credentials into browser code.
- `tools/package_data.py`: generates compressed per-lake NPZ cubes and
  website assets from the original workspace, validating hashes and cases.
- `tools/build_site.py`: assembles a checksum-pinned Pages artifact with a
  900 MB size guard. Generated data are not Git-tracked.
- `.github/workflows/`: tests and release-pinned GitHub Pages deployment.
- `reproduce/`: original generation scripts, without their large inputs.
- `data_release.json`: immutable release version and asset checksums.

Release `v1.0.0` contains 40 lakes, 2,880 validated numerical cases and
40 assumed calm cases. Its two ZIPs total 372,943,816 bytes; the assembled
site is 371,585,816 bytes. The packaging process checks every case's
status, grid hash, scenario, wet-cell count and maximum and round-trips the
numeric cube. Independently checked all 40 NPZ hashes and selected Taupō and
Pupuke grids and coordinates against the original data. GitHub's Tests
workflow passed; headless Chrome loaded the assembled site and a live
seven-day Open-Meteo forecast. The initial release-triggered Pages workflow
downloaded and verified both assets and built/uploaded the artifact, but its
deployment failed while the repository was private. The owner subsequently
made the repository public and enabled Pages with GitHub Actions. A manually
triggered deployment succeeded; the public site loaded a live forecast in
Chrome, and the Python default data endpoint returned a Taupō grid.
Run `python -m unittest discover -s tests -v` after installing the package.

Python and the site must agree on half-up wind speed/direction selection,
360-degree wrapping, 0–30 m/s bounds, and the assumed calm below 2.5 m/s.
The website wind chart converts m/s to km/h for display only, pins its
labelled y-axis while scrolling, and labels x ticks in Pacific/Auckland time.
On mobile the chart starts collapsed and expands the map area when opened;
the compact legend retains all 0.25 m ticks in alternating columns.
Do not silently treat NaN/missing areas as land or as zero waves. Time
series use timezone-aware UTC instants; horizontal CRS is EPSG:2193.
Water levels, model physics, coverage and simulated stationary behavior
have not been scientifically validated. The product is not a safety forecast.
Taupō bed data uses Moturiki 1953 and other grids use NZVD2016; many levels
have unverified datums or are grid-relative estimates. Preserve each level's
qualification and never mix results generated with different inputs.

Check licenses and third-party rights before redistribution. GeoFabrics is
CC BY-SA 4.0, LINZ polygons CC BY 4.0 and Hayward's Taupō dataset CC BY 4.0,
with underlying bathymetry rights unconfirmed. Keep sensitive data and
credentials out of Git. GitHub Pages sites are public; a private repository
requires an eligible plan to enable Pages. This repository is now public.
Do not change visibility or billing without the owner's approval.
