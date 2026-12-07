# Data and model regeneration

Raw input archives and all SWAN working directories are intentionally excluded
from Git. Release ZIPs preserve the derived lookup and site data, not raw
surveys. Exact reconstruction depends on third-party files, historical LINZ
polygons and software remaining available. Record hashes and archive stable
inputs elsewhere if exact reproducibility matters; do not overwrite existing
research data.

The scripts in `reproduce/` are the original research scripts, with paths
relative to that directory. They require Python with NumPy, SciPy,
Matplotlib, Pillow, pyproj and netCDF4; SWAN 40.91ABC is expected at
`C:\Program Files\swan\swan.exe`. Supply the bundled `site/vendor/leaflet`
as `reproduce/vendor/leaflet` for grid/map generation. The original process
also used downloaded intermediate polygon and index JSONs; it is not a
single-command clean-room pipeline.

1. Download Pearson et al.'s [Zenodo DEM](https://doi.org/10.5281/zenodo.16734446)
   and source-class archive. The verified 25,533,071,360-byte DEM tar has
   MD5 `7c7f96b3c7ccffcde89091d54e1c6b6d`; source-class tar MD5 is
   `ffe24f8a054a876b1789f6db1a06b3ff`. Lake-class code is 9; these are
   derived raster cells, not original sonar soundings. Alternatively the
   exporter can use HTTP range requests when supplied a verified tar member
   index. Data terms are CC BY-SA 4.0 with third-party caveats.
2. Fetch LINZ [lake polygons](https://services.arcgis.com/xdsHIIxuCWByZiCB/arcgis/rest/services/NZ_Lake_Polygons_Topo_1_50k/FeatureServer/0)
   in EPSG:2193 (CC BY 4.0), retain names/OBJECTIDs/t50_fid, and identify
   candidates intersecting the 58 lake-cell tile bounding boxes.
   `assign_lake_cells.py` needs `data/geofabrics/lake_tiles.json`,
   `linz_lake_candidates.json` and `data_source.tar`; it writes per-tile
   assignments and summary. `export_lake_xyz.py` also needs
   `lake_dem_members.json`. These indexes and candidate queries were
   previously constructed during research and are described, but not fully
   automated, in [project history](PROJECT_HISTORY.md). Unmatched/overlapping
   cells must remain flagged. Copies of the historical tile and tar-member
   indexes are provided in `reproduce/`; place them in
   `reproduce/data/geofabrics/` to run the scripts, and verify them against
   the original archives before reuse.
3. Obtain Hayward's [Taupō DEM](https://doi.org/10.5281/zenodo.6867585)
   independently (CC BY 4.0, third-party bathymetry rights unconfirmed).
   `make_lake_grids.py` needs the XYZ manifest, LINZ outlines, top-30
   inventory and `data/taupo_hayward_2022/smallDEM.xyz`; it makes 200 × 200
   grids. National grids use NZVD2016; Taupō uses Moturiki 1953. Do not mix
   datums or assume lake levels from bed cells.
4. Generate the SWAN inventory and explicitly review each water level.
   `swan_lakes.py prepare` uses only the original LINZ/Taupō rules and does
   **not** recreate the 17 later approximations automatically. Their exact
   scenarios, qualifications and discrepancy overrides are in
   `reproduce/provisional_levels_20261205.json` and [DATA_ACCESS.md](DATA_ACCESS.md).
   Preserve existing model cases and run `set-level` before creating new
   cases. Compute all 72 nonzero wind cases and assumed calm for each lake;
   never treat numerical convergence as scientific validation.
5. Run `tools/package_data.py` against the completed original workspace, as
   described in [deployment](DEPLOYMENT.md). It requires matching grid
   hashes, case metadata and successful numerical status.

Input source URLs, size, MD5 values, contact actions, assumptions, licenses,
coverage and unresolved questions are documented in
[project history](PROJECT_HISTORY.md) and [DATA_ACCESS.md](DATA_ACCESS.md).
Map and data rights must be reviewed before public redistribution.

## Adding smoothed peak period to the preserved Hs library

The original 2,880 cases saved only Hs and depth. Tp must be calculated by
SWAN, not estimated from those values. New `swan_lakes.py` cases now also
request `BLOCK 'COMPGRID' NOHEADER 'tp.txt' LAYOUT 1 TPS`. For the existing
library, run the separate, resumable utility from this repository:

```powershell
# Initial real solver check; optional if the library has already been checked.
python tools\add_wave_period.py --workspace .. --output build\period-runs-tps --workers 1 --max-cases 1
# Resume that output and run every lake/case with four single-threaded solvers.
python tools\add_wave_period.py --workspace .. --output build\period-runs-tps --workers 4
# Only after every case validates:
python tools\package_data.py --workspace .. --period-data build\period-runs-tps --output build\release-v1.2 --version v1.2.0
```

Each rerun copies original input/bottom/metadata into the separate output,
adds TPS, preserves logs, checks normal solver termination and convergence,
and requires exact Hs/depth equality against the original. Successful cases
are reused only after source, executable and output checksums are checked.
SWAN -9 TPS exceptions are preserved as missing periods, including when Hs
is positive, with explicit `unavailable_tp_cells` counts. Their cause is not
inferred and no period is filled. Invalid zero periods on positive-Hs cells
are still rejected.
The original model directories are never overwritten. The default case
timeout is 600 seconds. A failed/incomplete existing directory is rejected:
inspect its logs and move that specifically identified case aside before a
retry; do not delete the original data or silently replace a successful case.

`run.lock` prevents concurrent rerun batches using the same output. If a
process was interrupted, verify the PID recorded there is no longer running
before removing that exact stale lock. `summary.json` is updated atomically
and records counts, failures, timings, provenance and per-case status.
Packaging rejects partial or failed batches and includes those provenance
records in the release. A separate output directory is required for each
immutable release; an existing release directory is not overwritten.

Historic Hs runs used approximately 27 solver-hours; four workers suggest
roughly seven hours, but this is only an estimate and depends on contention
and the actual TPS runs. The first real Taupo TPS check passed in 45 seconds,
with unchanged Hs/depth and periods 0.6444-3.067 s. Numerical convergence
and exact reproduction do not constitute observational validation.
The completed v1.2.0 four-worker batch took 7.96 hours before packaging,
with all 2,880 cases passing and zero failures.
