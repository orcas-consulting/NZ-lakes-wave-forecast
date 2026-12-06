# New Zealand lake bathymetry project

## Objective

Collect spatially referenced lake-bed measurements suitable for numerical
modelling, preferably original XYZ soundings or point clouds. Keep each lake
separate, preserve the original files and their provenance, and distinguish
measured soundings from gridded or interpolated products and map images.
Record access barriers and data-owner contacts in [DATA_ACCESS.md](DATA_ACCESS.md).
The user has explicitly approved a 25 GB download.

## Key discovery: national 8 m elevation grid

Pearson et al., *New Zealand 8m Nationwide Hydrologically Conditioned DEM and
Hydraulic Roughness Map*, https://doi.org/10.5281/zenodo.16734446. The record
states that the flood-modelling DEM incorporates measured bed elevations for
57 lakes, alongside land, river and ocean elevations. These are **derived grid
cells, not original survey points**. The associated paper reports 58 lakes;
do not assume that either count identifies which lakes are represented.

- Licence: CC BY-SA 4.0, https://creativecommons.org/licenses/by-sa/4.0/.
  Retain attribution and share-alike requirements for derivatives; consult the
  record for limitations and third-party data considerations.
- Downloaded and MD5-verified against the publisher: `data/geofabrics/tile_index.gpkg`
  (`21c3f4c70bfa232056759fc50ba87ddc`) and
  `data/geofabrics/data_source.tar` (`ffe24f8a054a876b1789f6db1a06b3ff`).
- Elevation archive: `data/geofabrics/hydrologically_conditioned_DEM.tar`,
  25,533,071,360 bytes, expected MD5 `7c7f96b3c7ccffcde89091d54e1c6b6d`,
  https://zenodo.org/api/records/16734446/files/hydrologically_conditioned_DEM.tar/content.
  The archive completed on 2026-12-01; its MD5 matches the published value
  `7c7f96b3c7ccffcde89091d54e1c6b6d`.
- The record describes NetCDF tiles, but the inspected archives contain
  individual GeoTIFFs named `tile_NNNN_8m_geofabric.tif`. The index is a
  GeoPackage, table `tiles_`, with tile name field `name` and CRS EPSG:2193.
  The source-class archive has matching tile names. Some tile names have leading
  zeros: preserve them.
- In the GeoFabrics source, data-source code `9` means lakes:
  https://github.com/rosepearson/GeoFabrics/blob/14c997b02a7766bd8268f8f38625d9e5e81345ba/src/geofabrics/dem.py.
  The released source-class TIFF `tile_4023_8m_geofabric.tif` also embeds
  this mapping in GDAL metadata, confirming it applies to the release. Compare
  corresponding source and DEM pixel grids before using the mask. A complete
  scan of all 526 source tiles
  found code 9 in 58 tiles, with 35,485,641 classified cells. The resulting
  tile IDs, counts and bounding boxes are in `data/geofabrics/lake_tiles.json`.
  This is a count of tiles and cells, **not** a count of lakes.
- Source-class TIFFs inspected: 3,750 by 3,750 cells, 8 m pixel size, horizontal
  EPSG:2193, affine information in GeoTIFF tags 33550 and 33922. The pixel
  centre is `x = origin_x + (column + 0.5) * 8`,
  `y = origin_y - (row + 0.5) * 8`. Read each DEM's own tags instead of
  blindly assuming alignment. The first downloaded DEM tile
  (`tile_0003_8m_geofabric.tif`, not a lake tile) declares `ground elevation`,
  units `m` and vertical datum `EPSG:7839` in GDAL metadata; pyproj identifies
  EPSG:7839 as NZVD2016 height. Verify these tags on each lake tile before
  transferring this information to output. Do not equate elevation with water
  depth or guess a water level.
- LINZ [NZ Lake Polygons (Topo, 1:50k)](https://services.arcgis.com/xdsHIIxuCWByZiCB/arcgis/rest/services/NZ_Lake_Polygons_Topo_1_50k/FeatureServer/0)
  supplies shoreline polygons and names, not bathymetry. Its
  [item metadata](https://www.arcgis.com/sharing/rest/content/items/f7e67340a0d442d1b71b1ad9374262a2?f=pjson)
  specifies CC BY 4.0. Use EPSG:2193, preserve `OBJECTID` and `t50_fid`,
  attribute LINZ and flag unnamed, unmatched and overlapping cells rather
  than guessing names. Shorelines may differ from the survey date or mask.
  The first three candidate tile bounds intersect polygons including Lake
  Pupuke and Northland lakes, but these are only possible matches until their
  source-cell locations are checked. Candidate LINZ features intersecting
  all 58 lake-cell bounding boxes were downloaded to
  `data/geofabrics/linz_lake_candidates.json`: 1,174 polygons, including 1,053
  without names. These are candidates, not 1,174 surveyed lakes. The source-cell
  matcher `assign_lake_cells.py` writes compressed per-tile cell assignments
  and a summary; it flags no polygon as -1 and overlapping polygons as -2.
  Ring parity handles islands and holes. Inclusion exactly on a boundary is
  undefined and shoreline disagreement can leave survey cells unmatched.
  The run completed with `data/geofabrics/cell_assignments/summary.json`:
  35,485,641 cells matched to 57 LINZ polygons (53 named and four unnamed),
  with five unmatched and zero overlapping polygon assignments. Names are in
  [LAKE_COVERAGE.md](LAKE_COVERAGE.md). These are matched polygons, not proof
  of 57 separate original surveys or complete coverage. A focused check of
  the Lake Pupuke tile assigned all 16,634 lake-source cells to LINZ
  `OBJECTID=1848`.
- Expected next steps: verify full archive; identify all lake-class cells;
  match them against authoritative named lake polygons, taking care around
  islands, neighbouring lakes and tiles crossing boundaries. Produce one
  file per confidently identified lake, combining all its tiles without
  duplicate cells. Retain the original grid and mask, source-class code,
  spatial reference, vertical metadata, original resolution, attribution,
  and quality caveats. Flag unmatched or ambiguous features rather than
  inventing names. Verify counts, coordinate ranges, and source-mask alignment.
  A separate XYZ export can represent grid-cell centres but is not a sonar
  point cloud.
- HTTP byte ranges were tested successfully on the elevation tar, so targeted
  extraction is an alternative if the full download is unavailable. A separate
  archive-member index is complete at
  `data/geofabrics/lake_dem_members.json` (58 entries). Its Pupuke offset
  was independently checked against the remote tar header.
  `export_lake_xyz.py` uses that index
  and the completed assignment summary to fetch individual lake-bearing TIFFs
  and make gzip-compressed XYZ CSV files under `data/lakes/`. It validates
  source/DEM alignment and vertical metadata and writes a manifest only on
  complete success; existing output is deliberately not overwritten. The
  member downloads do not have publisher-provided individual checksums;
  check the full archive's published MD5 when the national download completes.
  The exporter completed all 58 tiles and wrote 58 files (57 matched polygons
  and one unmatched-cell file) plus `data/lakes/manifest.json`. The first file,
  `data/lakes/Lake_Pupuke__linz_1848.csv.gz`, was verified row-for-row against
  `data/example_lake_pupuke/Lake_Pupuke__linz_1848.csv.gz`: 16,634 data rows.
  The example includes `metadata.json` and is a one-tile example; check the
  complete run for additional tiles. The cached DEM tile's SHA-256 is
  `0dca8eae19a25e5a5719c8d8fe3c48ca62e15030dfe3cbec703c4db1ab2d366a`
  (locally calculated, not a publisher checksum).
  The exporter checked per-file counts against the assignment summary. A
  separate validation compared all 58 cached TIFFs against the verified
  archive and found identical SHA-256 hashes.

## Lake grids and local map

The user requested 200 by 200 grids and images for all available lakes in a
local zoomable map. The national largest 30 should not be silently replaced
by smaller lakes: the LINZ ranking includes 19 with lake-classified DEM cells
and 11 without, including Taupō. `data/largest_30_lakes.json` records that
ranking, using LINZ named polygon `Shape__Area` (and including reservoirs
and lagoons). `data/all_lake_outlines.json` has the 57 matched polygons plus
the 11 missing top-30 polygons. Multiple lakes can have the same name; retain LINZ OBJECTID.
`make_lake_grids.py` produced 57 national DEM grids and images under
`data/lake_grids_refined/`, with `lake_map_template.html` as the map template.
The map also contains one separate Taupō model grid in Moturiki 1953; ten
of the top 30 lakes still lack a grid. Existing national-grid values remain
in NZVD2016.
The earlier `data/lake_grids/` is superseded: its point-centre-only aggregation
caused artificial stripes in small lakes. The generator requires the finished
XYZ manifest, NumPy, SciPy, Matplotlib, Pillow, pyproj, netCDF4 and the
bundled Leaflet assets in `vendor/leaflet/`.

The 200 by 200 cells cover each LINZ polygon's bounding box in EPSG:2193.
Each value is the mean of contributing lake-classified 8 m cell centres.
When either output cell dimension is finer than 8 m, otherwise empty output
cells whose centres lie within a source 8 m pixel footprint take that pixel's
value; no coverage is extrapolated. NetCDF stores x/y centres, counts, CRS,
vertical datum and `grid_method` (0 no data, 1 mean, 2 footprint resampling);
CSV is a bare array with north-to-south row ordering, so use NetCDF for
georeferencing. Both carry elevation above NZVD2016, not water depth. The PNG
map overlays are reprojected to Web Mercator; colours are scaled per lake.
Leaflet and the interface work locally; the OpenStreetMap basemap needs
internet access. See [LAKE_GRIDS_README.md](LAKE_GRIDS_README.md).

All 57 national refined NetCDF and CSV shapes, counts, coordinate directions,
masks, method flags and PNGs were verified. Pupuke means and footprint cells
were independently recomputed from its original XYZ. Taupō's 200-by-200
means were independently recomputed from all 245,370 polygon-selected source
centres, and its NetCDF datum checked. The updated map was rendered in a
headless browser; its list includes Taupō and its distinct datum. A local map
server was started in PowerShell session `1609`
at `http://127.0.0.1:50849/`; this port is ephemeral. To restart, use the
command in the readme. Do not stop or interfere with other local services.

## Other confirmed leads

- Lake Taupō: [Hayward's 2022 Zenodo figure dataset](https://doi.org/10.5281/zenodo.6867585)
  contains DEM XYZ files in a 1.39 GB ZIP, labelled CC BY 4.0. Selectively
  extracted originals are in `data/taupo_hayward_2022/`. The matching
  [2023 paper](https://doi.org/10.5194/nhess-23-955-2023) states that its
  elevation model combines NIWA bathymetry with Waikato Regional Council
  LiDAR, in NZTM/NZGD2000 horizontally and Moturiki 1953 vertically, with
  a 356.9 m scenario water level. **Do not assume NZVD2016** or treat this
  level as a current observation. `smallDEM.xyz` is a 50 m-spaced,
  2,178,967-point land-and-lake model covering the LINZ lake bounding box;
  245,370 centres lie inside the LINZ polygon, and 669 of these exceed the
  model's scenario lake level, so a polygon alone is not a bed-only mask.
  The source archive includes other local DEMs; check individual grids and
  their provenance. These are processed model grids, not raw soundings.
  The full ZIP has not been downloaded and its publisher MD5 has not been
  checked; selected members are checked with ZIP CRC on extraction. Confirm
  any underlying third-party permissions with NIWA before redistribution.
  The local grid/map now includes Taupō separately. `make_lake_grids.py
  --add-taupo` generated its 200-by-200 grid by averaging 50 m source centres
  inside the LINZ polygon, without a water-level or datum conversion.
  The NetCDF and map identify Moturiki 1953 and flag that the model combines
  land and bathymetry. [DATA_ACCESS.md](DATA_ACCESS.md) has contact details
  and outstanding questions.
- NIWA lists historical charts for many named lakes, generally compiled from
  1966 onward: https://niwa.co.nz/coasts/charts. These are chart products,
  not necessarily downloadable vector contours or original soundings.
- NIWA's indexed catalogue describes digitized isobath labels:
  https://dc.niwa.co.nz/niwa_dc/srv/api/records/f22c5512-6905-40e7-b91f-b7754f44da14.
  That hostname did not resolve during this investigation. Request the
  **isobath line geometries and depth attributes**, not merely the labels.
- NIWA's 2024 multibeam survey of Lake Wānaka provides a newer, high-value
  lead: https://niwa.co.nz/news/lake-wanaka-mapped-exquisite-detail.
- NIWA and Northland Regional Council surveyed 25 dune lakes:
  https://niwa.co.nz/lakes/freshwater-update/freshwater-update-66-july-2015/lakebeds-mapped-northland.
- GNS maps cover Rotorua, Rotoiti, Rotomahana, Tarawera and Rotomā:
  https://www.gns.cri.nz/data-and-resources/rotorua-lakes-map-collection/.
  These are map products; request the underlying surveys separately.
- Historic GNS chart scans for Te Anau and Wakatipu appear in the government
  catalogue. They are image scans, not elevation rasters; do not treat their
  pixel colours as depth values. Example:
  https://catalogue.data.govt.nz/dataset/qmap-18-wakatipu-e41-queenstown-lake-bathymetry-sheet.
- Hughes et al. report multibeam bathymetry for South Island lakes including
  Rotoroa, Rotoiti and Mapourika: https://doi.org/10.1016/j.geomorph.2024.109359.
  Availability of the underlying grids needs confirmation with the authors.

## Working principles

Do not fabricate coverage or claim that all NZ lakes have been collected.
Avoid overwriting existing files or deleting shared data. Keep credentials out
of files. Record source URLs, dates, terms, horizontal and vertical datums,
units, point type, survey date, quality and processing assumptions. Do not
reproduce restricted maps or bypass a login. Update this file and the access
document as findings and verified download status change.

## Stationary SWAN wave lookup prototype

**Distribution sizing, 6 December 2026:** the user created
`https://github.com/orcas-consulting/NZ-lakes-wave-forecast.git`; read-only
`git ls-remote` succeeded but returned no refs. No files were pushed. Across
all 40 lakes and 2,880 validated nonzero cases, an in-memory benchmark
compressed each lake's 72 × 200 × 200 Hs grid cube using NumPy NPZ/ZIP.
Sizes were 117,033,982 bytes as float32, 46,355,937 bytes as millimetre-scaled
uint16, and 18,464,851 bytes as centimetre-scaled uint16 (65535 as missing).
Maximum absolute errors relative to the retained SWAN text output were
approximately 0.000000237 m, 0.0005 m and 0.005 m respectively. The 2,920
palette3 overlays, including 40 assumed calm fields, total 92,618,204 bytes;
labelled previews, metadata and source files are additional. These are
measurements, not files that have been generated or published. Float32 plus
overlays is about 210 MB before metadata; mm integers plus overlays about
139 MB. Float32 is effectively lossless for this output and already fits
comfortably under the 1 GB GitHub Pages limit. If using scaled integers in
future, explicitly retain the missing mask and fail on overflow; the largest
observed Hs in this benchmark was 4.446 m. Keep original results and validate
the chosen output format and future model ranges before publishing.

**Forecast horizon, 6 December 2026:** the viewer now requests a rolling
seven days via Open-Meteo `forecast_hours=169` (the current hour plus 168
subsequent hourly timestamps) and `timeformat=unixtime`. The server passes
the UTC instants through; the browser converts each to Pacific/Auckland,
shows the selected UTC offset, and preserves selection by instant so a
repeated daylight-saving hour is not confused with the other occurrence.
The wind chart allocates 12 pixels per hourly interval and scrolls
horizontally, while the slider still reaches every timestamp. The server was
restarted on `http://127.0.0.1:51664/swan_viewer.html` in detached PowerShell
session `2121`; users must reload any existing viewer tabs. The live server
and upstream returned 169 hourly values spanning exactly 168 hours.
Fifteen SWAN/server unit tests passed; a JavaScript runtime check verified
the last slider hour, chart width, repeated DST hours and refresh selection.
Browser tools timed out, so a visual interaction test remains outstanding.

**Current state, 5 December 2026:** the user explicitly authorised estimates
and inference for the 17 previously blocked lakes, provided uncertainties are
reported. Their levels are now recorded in
`data/swan_models/provisional_levels_20261205.json` and the active inventory;
the original inventory is preserved at
`data/swan_models/inventory_before_estimates_20261205.json`. All 40 lakes
have an assumed calm field and all 17 new calm masks and PNGs were verified.
The estimated reference numbers include historic gauge stages, secondary
published surface elevations, and very uncertain grid-relative offsets
derived from maximum depths. An offset is not an observed absolute water
level. Benmore and Aviemore were unblocked with explicit per-lake discrepancy
reviews, despite unresolved survey/level conflicts. The viewer warns visibly
for all 17; lake details contain the individual source qualification. Reload
the viewer to see the updated inventory. [DATA_ACCESS.md](DATA_ACCESS.md) has
the full lake table, uncertainties, provenance and contact actions.

Rotorua's 10 m/s north case passed the numerical gate. A detached serial
batch was run in PowerShell session `2075` for the other 1,223 nonzero
cases: `python -u swan_lakes.py batch --max-cases 1223 --max-seconds 604800 --case-timeout 300`.
Its output is `data/swan_models/batch_estimated_20261205.log`. The process
completed with exit code 0, with 1,223 new cases and no failures or timeouts.
All 1,224 nonzero cases for the 17 lakes were independently verified for
status, level, Hs shape, finite values, wet count and maximum; all 2,448
palette3 PNGs passed image checks. Across all 40 lakes there are 2,880
numerically checked nonzero cases and 40 assumed calm fields. The batch
continues after recorded numerical failures, with failed cases not displayed.
Existing cases were not changed. Fourteen SWAN/server unit tests passed.
The running viewer served the updated HTML, inventory and a validated new
case and PNG over HTTP. A JavaScript runtime check exercised lake selection,
showing and clearing the high/very-high warning and displaying the individual
qualification. Attempts to connect the browser tools timed out, so an actual
browser interaction check remains outstanding. See [SWAN_README.md](SWAN_README.md).

**Earlier water-level review, 5 December 2026:** `reference_level` assigns Taupō
356.9 m Moturiki 1953 from the Hayward scenario; the other 22 ready lakes use
nonzero LINZ Topo water-body elevations above unspecified mean sea level,
treated approximately as NZVD2016 without a verified datum conversion.
SWAN computes positive-down bed `reference_level - bed_elevation` and sets
the water surface to zero; its lookup does not ingest time-varying lake
levels. This is a fixed scenario, not a measured mean or live level.
Excluded Rotorua and Bay of Plenty Rotoiti have secondary-source elevation
leads (280 and 279 m respectively) that look numerically plausible against
their grids but have unverified datums, dates and primary sources; do not
silently promote them to observed NZVD2016 levels. Benmore and Aviemore have
29.07 m and 34.79 m between the existing Topo reference and highest grid bed.
That check is a heuristic, not proof of bad data; possible missing shallows
and source/datum/shoreline differences need investigation. Benmore's grid
minimum at 243.06 m would imply 118.94 m maximum depth at 362 m, versus a
secondary-source figure of 90 m; neither establishes the correct survey
datum or coverage. Details, exact sources and 17-lake follow-up are in
[DATA_ACCESS.md](DATA_ACCESS.md). No levels, cases or viewer status were
changed in this review.

The user wants a per-lake stationary SWAN lookup, images for each wind case,
and a local time-selectable wind/wave viewer. They specified wind speeds
0, 5, 10, 15, 20, 25 and 30 m/s, directions every 30 degrees, Open-Meteo,
explicitly labelled provisional levels if necessary. The initial bounded-run
instruction was later superseded by the request to run all cases. The 1 km² LINZ area screen used here is an
approximation to "decent size", not a validated boating-hazard threshold.
Fetch, depth and wind are more relevant to hazards. Outputs are uncalibrated
research scenarios and **not boating/safety forecasts**.

The implementation and full operating instructions are in
[swan_lakes.py](swan_lakes.py), [serve_swan.py](serve_swan.py),
[swan_viewer.html](swan_viewer.html) and [SWAN_README.md](SWAN_README.md).
Python dependencies already present in the terminal interpreter are NumPy,
netCDF4, Matplotlib, Pillow and pyproj. SWAN is installed at
`C:\Program Files\swan\swan.exe`; real execution reports version 40.91ABC.
The framework runs it directly with an `INPUT` file in a separate case
directory, sets one OpenMP thread, preserves logs, does not overwrite existing
cases, and supports a bounded serial batch and a one-lake batch. Do not launch
concurrent batches. The `swanrun.bat` launcher copies `.swn` to `INPUT`, invokes
the executable and renames files; the script deliberately preserves originals.

- **Full batch complete (exit code 0):** started 1 December 2026 about 13:58 NZDT; the user
  explicitly requested all SWAN cases, superseding the earlier instruction
  to leave no batch running. Detached PowerShell session `1837` ran
  `python -u swan_lakes.py batch --max-cases 1603 --max-seconds 604800 --case-timeout 300`
  serially with one solver thread, logging to
  `data/swan_models/batch_all_20261201_1357.log` (PowerShell UTF-16 encoding).
  It completed all 1,603
  then-missing nonzero cases for the 23 ready lakes, preserving existing
  cases with zero failures or timeouts, leaving 17 unresolved-level lakes blocked.
  Final verification found all 1,656 expected nonzero cases had `validated`
  status; every Hs array had 40,000 values and matched the recorded wet-cell
  count and maximum, and all 3,312 current palette3 PNGs passed image checks.
  With 23 assumed calm fields, all 1,679 lookup entries for the 23 ready lakes
  are available. This is numerical completion, not scientific validation.
  No solver calm runs
  are needed; the 23 assumed fields remain. The first three new cases
  (Te Anau 425, Wakatipu 312 and Wānaka 60687, 10 m/s from 30 degrees)
  completed and passed numerical checks, confirming the detached batch is
  progressing at the initial handoff. Do not start concurrent batches; inspect this session and
  the log first. The seven-day wall limit is a safety limit, not a predicted
  duration. Outputs may fail or time out, requiring later scientific review.
  The batch now continues after a ValueError only when the case has a
  recorded `quality_failed` status; unexpected errors still stop execution.
  Thirteen unit tests passed, including continuation after numerical failure.
  A nonzero final exit code reports failures even if later cases succeeded.
  Coverage totals below are the pre-batch baseline, not a live tally.
- `data/swan_models/inventory.json`: 40 polygons with grids and area ≥1 km²;
  historically 23 provisional-ready, 15 blocked because LINZ elevation was missing or zero,
  and Benmore and Aviemore blocked because the provisional level was 29.07 m
  and 34.79 m respectively above the maximum available bed. These are review
  flags, not proof either dataset is wrong. No missing national top-30 lake is
  invented or silently replaced. Inventory is generated once and not
  overwritten automatically. Each entry records LINZ OBJECTID, input grid
  SHA-256, bounds, coordinates, exact level and qualification. If a level or
  grid changes, preserve old cases and rebuild the entire affected case set;
  never mix cases made with different zero levels. `set-level` records source
  and qualification, verifies the grid hash and refuses existing cases; the
  exact bed datum is required unless `--approximate-datum` explicitly records
  the unverified assumption. The >10 m gate can only be overridden with an
  explicit `--discrepancy-review`. It does not verify the supplied source.
  See [SWAN_README.md](SWAN_README.md).
- Historical pre-full-batch coverage on 1 December 2026: 53 numerically checked nonzero-wind
  cases for 23 ready lakes. Each has 10 m/s from true north; Taupō has the
  other eleven 10 m/s directions and all twelve 5 m/s directions, and
  Waikaremoana has seven additional nonzero cases. Taupō's 5 m/s batch was
  ordered by the then-current forecast (270, 240 and 300 degrees first),
  then all remaining 30-degree directions. All 12 passed the numerical gate,
  at 98.39–99.71% against 98%; each had 13 removed-point warnings and 24,062
  valid wave cells. Arrays, maxima and images were checked after completion.
  At a subsequent forecast check all 61 remaining Taupō hours matched
  available fields (48 SWAN, 13 assumed calm); forecasts change.
  Waikaremoana has 5 m/s from 120, 180, 210, 270, 300 and
  330 degrees and 10 m/s from 0 and 330 degrees. Its cases each report 31
  removed-point warnings; its 582 m reference above unspecified mean sea
  level is only approximately treated as NZVD2016. All 23 ready lakes also
  have an assumed analytic calm field, so 76 of 1,679 requested lookup
  entries are available; 1,603 nonzero entries lack a validated result.
  The 17 blocked lakes have no cases or calm fields. A current Open-Meteo
  check found 61 of 61 remaining Waikaremoana hours mapped to available
  fields (49 SWAN and 12 analytic calm); this will change with forecasts.
  Inspect statuses directly for current counts, excluding `.attemptN`.
- `data/swan_models/<OBJECTID>/u<speed>_d<direction>/`: `case.json`,
  `bottom.txt`, `INPUT`, `PRINT`, `stdout.txt`, `norm_end`, `hs.txt`,
  `depth.txt` and `status.json`; numerically checked cases also have
  `hs_preview_palette3.png` and `hs_overlay_palette3.png`; older
  images including `palette2` are retained. Full-resolution 200-by-200 ASCII
  Hs and depths are SWAN outputs, with -9 and -99 output exception values,
  respectively, and north-to-south rows. No image is generated from a failed
  or unconverged case. `validated` is a basic **numerical** gate, not
  real-world validation. Check statuses on disk for current coverage.
- Taupō uses 356.9 m Moturiki 1953, the Hayward paper's model scenario,
  not a current or mean observation. Nonzero LINZ Topo elevations in the
  assignment summary are described as water-body elevation above mean sea
  level by https://docs.topo.linz.govt.nz/data-dictionary/tdd-class-lake_poly.html.
  Their exact datum, date and mean status are not established. Provisionally
  treating these numbers as NZVD2016 to match the national bed grids is an
  **unverified approximation**, potentially large enough to distort results,
  especially for shallow or regulated lakes. Zero values are conservatively
  blocked by default even if a real elevation might be zero; explicitly sourced
  scenarios can now be entered separately. Obtain observations and
  datum transformations; see [DATA_ACCESS.md](DATA_ACCESS.md).
- Bottom is `reference elevation - bed elevation`, positive downward, with
  reference water level zero and no vertical transformation. Unknown grid
  cells are exception -9999, **not assumed dry land**: exclusions can sever
  a lake and create false wave barriers. Above-level cells dry. The Taupō
  source combines land and bed elevations. Original input is 200 × 200 cell
  centres, SWAN has 199 meshes in x and y, and the bottom input is
  north-to-south (`idla=1`). Grid coordinates are translated to zero; source
  NZTM offset and spacings are in case metadata. SWAN `SET nor` is derived
  from projected true north at the lake midpoint, and `SET NAUTICAL` winds
  are clockwise **from true north**. Wind is spatially uniform and stationary.
- The spectral setup is 36 directions, 31 frequencies spanning 0.04–2 Hz,
  GEN3 WESTH and SWAN 40.91ABC defaults otherwise, with no supplied incoming
  boundary spectrum. Actual PRINT output reports breaking enabled, bottom
  friction and triads disabled, a 1 m/s minimum-wind parameter and the default
  1025 kg/m³ water density (seawater rather than freshwater). The effects of these
  choices and spatial/spectral resolution have not been sensitivity tested.
  Select and document freshwater physics and regenerate cases consistently
  before production; do not silently mix model configurations. SWAN removes
  isolated/one-dimensional wet points: the counts are recorded per case and
  may affect channels and connectivity.
- Normal termination alone is insufficient: quality checks require no SWAN
  error, the final printed convergence percentage to meet SWAN's printed
  criterion, 40,000 finite block values, no Hs on unknown/dry input, and depth
  agreement with input (including 0.05 m minimum depth and tolerance for
  SWAN's output precision/interpolation). A Te Anau case initially failed
  a 0.1 mm absolute tolerance at one cell (0.31621 m input, 0.3166 m
  output); the tolerance was changed to 1 mm and it passed revalidation.
  Other warnings remain in PRINT. Checks do not establish physical accuracy.
- The first Taupō 10 m/s from north case took 41.66 s on one thread and
  reached 99.53% against a 98% convergence criterion, max Hs 0.9062 m,
  with 13 point-removal warnings. Its 24,062 wet outputs were checked
  against input depth and orientation. All 12 Taupō 10 m/s directions have
  passed the numerical gate. A 300-degree attempt timed out because the old
  batch consumed its remaining 26 seconds on that case; it is retained as
  `.attempt1`, and a full retry passed. The Taupō zero-wind test timed out
  after 100 s: iteration 26 reached only 13.62% of wet points against the
  required 98%. Waikaremoana's historical SWAN calm case passed and gave
  zero; both historical `u00_d000` directories are preserved and are not
  used by the viewer.
  Runtime varies by lake and wind;
  thousands of cases would take substantial computing time. Missing,
  failed, timed-out and non-converged cases must not be shown as results.
  Per the user's instruction, calm is instead an explicitly assumed Hs=0
  field, not a SWAN simulation. `python swan_lakes.py calm` creates it once
  per ready lake in `calm_analytic`, with case metadata, `analytic_calm`
  status, ASCII values and palette3 images. Known cells strictly below the
  provisional water level are zero; dry and unknown cells are masked.
  There are no residual waves in this assumption. Each of the 23 generated
  masks was independently checked against its grid and level. The viewer
  rounds forecast speeds below 2.5 m/s to calm, explicitly warning when the
  wind is nonzero. Blocked lakes cannot get defensible masks. Run and retry
  reject zero; historical case files remain untouched. The bounded
  batch prioritizes 10, 15, 5, 20, 25 and 30 m/s, with directions
  and lakes inside each speed, and skips existing directories even if failed.
  It will not start a new case when less than the per-case timeout remains.
  `retry` preserves a failed/timeout/quality-failed directory as `.attemptN`
  before retrying; inspect failures rather than hiding them.
- The viewer serves through `python -u serve_swan.py`: loopback only,
  explicit file allowlist, no authentication, random port printed on startup.
  At handoff its detached server is session `1808` and the URL is
  `http://127.0.0.1:51664/swan_viewer.html`; verify before relying on it and
  do not disturb other services. Other users on the same host may access it.
  It automatically loads 3-day hourly Open-Meteo forecasts on startup and
  lake selection; manual case controls were removed at the user's request.
  The page caches successful responses in memory per LINZ OBJECTID for five
  minutes, checking expiry every 15 seconds while visible and on visibility
  return. Refresh forecast bypasses the cache. This detects provider updates
  within about five minutes, not instantly; no model issue time is available.
  The cache does not persist after reload. Concurrent same-lake requests
  are shared, late results cannot replace another selected lake, and updates
  preserve the selected timestamp if present. Failed refreshes explicitly
  label the older response with its original fetch time and retry in five
  minutes; a failed first fetch does not display another lake's data.
  The main safety notice is plain language: not for boating/safety and not
  validated against real measurements. Hover/click circled information
  controls hold lake/datum metadata, lookup caveats, attribution/licences
  and forecast-update details, with keyboard activation and Escape dismissal.
  Wave display still uses nearest speed/direction
  (no interpolation), disallowing over 30 m/s, reporting missing/failed cases,
  showing retrieval time and warning on forecast age over two hours when a
  time is selected. The forecast timeline overlays the bottom of the map:
  it plots hourly wind speed, shows travel-direction arrows every three
  hours and at the selected hour for nonzero winds, and labels the selected
  forecast's meteorological from direction. The selected marker follows the
  hour slider, previous/next buttons and chart clicks. Missing speeds
  create line gaps; invalid or out-of-range winds still have a selected
  timeline position but cannot select a wave result. Times are displayed
  in Pacific/Auckland. The chart and on-map colour bar scroll when needed
  on narrow screens. Forecast arrays must be nonempty and aligned; malformed
  responses produce an explicit error. The map colour bar and images share
  a fixed 0–4 m Hs colour scale, clipping higher
  values. The `palette3` rendering maps Hs to colour position by
  `sqrt(Hs / 4)`, expanding the low-wave range. The viewer legend and preview
  colourbars have ticks every 0.25 m at the corresponding nonlinear positions.
  [swan_palette.json](swan_palette.json) stores colours sampled from
  the user's supplied colour bar, low-to-high dark blue, teal, green,
  yellow/orange, red, purple; the viewer legend uses the same stops.
  `python swan_lakes.py render` adds palette3 image pairs to validated and
  analytic-calm cases
  without overwriting original images; it skips complete pairs and rejects
  partial pairs. Existing outputs use this palette version, so do not edit
  the palette in place and assume rendered images will update automatically.
  One WIND arrow is centred at the lake's inventory coordinates, pointing
  towards travel direction (the forecast meteorological "from"
  direction plus 180 degrees). Forecast directions are not rounded for the
  arrow, even though wave cases are; a nonzero light wind keeps its arrow
  when rounded to calm, while zero wind has no arrow. It is not a wave
  direction: existing SWAN outputs store Hs and depth, not direction.
  Results assume uniform steady wind at one Open-Meteo grid point;
  no gusts or time-evolving wave growth. Leaflet is local; OpenStreetMap
  tiles and forecasts need internet. The free Open-Meteo API is
  non-commercial only with rate limits and CC BY 4.0 attribution:
  https://open-meteo.com/en/terms. Confirm deployment terms before commercial
  use. A user encountered `Forecast unavailable: Failed to fetch` in an old
  browser tab at port 49631, which was no longer serving the application;
  that does not establish why its direct cross-origin Open-Meteo request
  failed. The viewer now requests the same-origin
  `/api/forecast?lake=<OBJECTID>`, and the local server looks up lake
  coordinates from the inventory and calls the fixed Open-Meteo endpoint
  with a 15-second timeout. Unknown IDs, arbitrary parameters and upstream
  HTTP/network failures are reported explicitly. No arbitrary URL proxy,
  silent fallback or provider credentials are involved. A real Taupō request
  returned 72 hourly values in 0.58 s and a headless browser exercised the
  forecast button and time selection end-to-end. Use the current viewer URL,
  not stale tabs. This global forecast is a temporary stand-in: the user has
  a fine-resolution forecast they intend to integrate later. Its API, data
  format, licensing and temporal coverage have not yet been supplied.
  A separate browser test checked image display, absent cases and
  out-of-range winds.
- Focused tests: `python -m unittest -v test_swan_lakes test_serve_swan`
  passed 12 tests; Pylance syntax checks passed for the modified Python
  files. An isolated headless Chrome test exercised Waikaremoana's manual
  wave, mocked forecast wave and calm timeline selections, rounding warning,
  palette legend and image URLs. A later isolated Chrome test verified
  17 non-overlapping 0.25 m tick labels, their square-root positions, the
  new image, and wind-arrow direction and zero-wind behaviour. A further
  isolated Chrome test checked graph selection, missing/out-of-range data,
  manual mode, malformed forecasts, lake changes, and desktop/mobile
  overlay layout; another loaded a live 72-hour Taupō forecast and selected
  a time. Live forecast and new local resource
  endpoints also returned successfully. After the automatic-forecast UI
  change, an isolated Chrome test verified startup/selection auto-fetch,
  cache reuse and expiry, refreshed values with timestamp selection preserved,
  forced refresh, explicit cached-data errors, retry backoff, new-lake
  failure, hover/click/Escape information panels and mobile page width.
  A separate live browser check loaded Taupō automatically, fetched its
  real forecast, displayed the wave overlay and timeline, and was visually
  inspected with the simplified sidebar.
  Review case logs, obtain water
  levels and resolve blockers; then run the remaining speed/direction cases,
  inspect failures, test sensitivity/calibrate against observations and
  establish rights before redistributing derivative grids. No claim has been
  made that this incomplete lookup is a usable operational forecast.
