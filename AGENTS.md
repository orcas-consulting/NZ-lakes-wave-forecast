# Agent handoff

This repository contains an experimental NZ lake-wave viewer and Python
lookup package. Read [README.md](README.md), [docs/MODEL.md](docs/MODEL.md),
[docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) and
[docs/REGENERATION.md](docs/REGENERATION.md) before changing it. The complete
earlier research, exact sources, model assumptions and access barriers are in
[docs/PROJECT_HISTORY.md](docs/PROJECT_HISTORY.md) and
[docs/DATA_ACCESS.md](docs/DATA_ACCESS.md). Maintain this handoff as the
project changes.

- `src/nz_lake_waves/`: numeric Hs and optional TPS peak-period lookup and
  NetCDF export (`include_tp=True`, CLI `--include-tp`).
- `site/`: static Leaflet viewer; Open-Meteo is a temporary non-commercial
  wind source. Ripple integration is desired later but no interface has been
  supplied. Never put credentials into browser code.
- `tools/package_data.py`: generates compressed per-lake NPZ cubes and
  website assets from the original workspace, validating hashes and cases.
- `tools/build_site.py`: assembles a checksum-pinned Pages artifact with a
  900 MB size guard. Generated data are not Git-tracked.
- `tools/benchmark_forecast.py`: sequential 14-day lookup/NetCDF benchmark
  using explicitly synthetic winds; see [docs/PERFORMANCE.md](docs/PERFORMANCE.md).
- `tools/sync_preview.py`: regenerate the original workspace's local viewer
  from `site/index.html` after every website change. Never edit that generated
  preview separately; it embeds the verified period summary, and adjusts
  asset and source-document paths. Supply `--site-data` if the pinned ZIP is
  not at `build/release-v1.2/site-data.zip`.
- `tools/period_maxima.py`: derives a compact maximum TPS and unavailable-cell
  count per case from validated, checksum-pinned release provenance. The site
  builder and preview sync share this generator; never maintain maxima by hand.
- `tools/add_wave_period.py`: separate, resumable real SWAN TPS reruns;
  preserve original cases and require exact original Hs/depth reproduction.
- `.github/workflows/`: tests and release-pinned GitHub Pages deployment.
- `reproduce/`: original generation scripts, without their large inputs.
- `data_release.json`: immutable release version and asset checksums.

Initial release `v1.0.0` contains 40 lakes, 2,880 validated numerical cases and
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
Run `python -m unittest discover -s tests -v` after installing
`python -m pip install -e ".[data]"` (Pillow is needed for packaging-tool tests).

## 3 m colour release

`v1.1.0` contains 117,275,082-byte `lookup.zip` (SHA-256
`50e8a322842c9918206fe92cf4ec22b3b8a4ddb9ad506ce62d44ed1754f408c1`)
and 260,202,965-byte `site-data.zip` (SHA-256
`dd08a69e6b5495f597089467d7662e35477041514450e50b4e72a5777c6f810e`).
The assembled site is 376,123,326 bytes, comfortably below 900 MB.
All 40 NPZ payloads are byte-for-byte unchanged from v1.0.0; the ZIP checksum
changes because archive metadata changed. All 2,920 palette4 overlays retain
their prior alpha coverage and all 2,920 labelled previews passed image
checks. Representative colours were recomputed exactly from `sqrt(Hs/3)`.
Numeric values above 3 m remain unchanged (Taupo's strongest stored case
reaches 4.446 m); only their displayed colour clips.

The original local preview was synchronised from the canonical UI and
browser-tested at 390x844, 360x640 and 1280x900: all 13 quarter-metre ticks
fit without overlap, palette4 overlays load, km/h axis/weekday labels remain,
and the mobile chart toggle works. The preview server is detached session
2227 at `http://127.0.0.1:51664/swan_viewer.html`; leave it running.
Nine repository tests and 17 original SWAN/server tests passed after the
TPS changes. This colour-only data release still has no Tp cube.
Release assets were uploaded and their sizes/SHA-256 digests independently
confirmed by GitHub before publication. Main commit `318b09c` passed Tests
run `47678821052` and Pages deployment `47678821024`. The initial release-tag
deploy was rejected because the `github-pages` environment permits only
`main`; the workflow now dispatches `main` on release publication instead
of weakening that protection. The live page matches the committed canonical
HTML (LF versus the Windows working copy's CRLF), reports v1.1.0, and serves
matching palette4 assets. All three viewport checks also passed on the public
site, and the Python default data endpoint returned a v1.1.0 Taupo grid.

## Completed peak-period release

The owner explicitly selected **smoothed spectral peak period, SWAN TPS**,
and authorised regenerating all 40 lakes. Original cases contain no periods
or spectra; do not manufacture Tp from Hs. TPS is undefined for calm or
zero-Hs cells, represented by NaN. Release v1.2.0 contains Tp for all 40 lakes;
the older Hs-only releases explicitly reject a Tp request.
The website shows a single maximum-available-Tp banner for the selected case,
not a Tp map. Calm is undefined; cases with missing TPS cells are flagged,
because their true maximum may exceed the maximum of available values.

A real Taupo `60683/u05_d000` rerun passed in 45.14 seconds, reproduced
original Hs and depth exactly, and returned TPS 0.6444-3.067 seconds.
The full 2,880-case batch in detached PowerShell session **2274** completed
with exit code 0: all cases validated, zero failures, four workers with
`OMP_NUM_THREADS=1`, 28,669 seconds (7.96 hours) before packaging.
Its output is `build/period-runs-tps/`; the final `summary.json` includes
per-case source/solver/TPS hashes and quality records. The active lock was
removed on normal completion. Do not start a duplicate regeneration.

An initial batch in session 2235 was stopped after discovering that SWAN
can report its -9 TPS exception on cells with positive Hs (two cells in
Taupo `u05_d030`, Hs 0.008165-0.008527 m). The original all-positive-period
check was too strict. These cells now remain NaN, with explicit
`unavailable_tp_cells` counts in case status, console output and provenance;
zero or other invalid period values are still rejected. Tp and Hs masks can
differ. Nine rejected and four interrupted generated attempts were preserved
in `build/period-runs-tps-attempts-20261207/`; 53 successful cases were kept.
The replacement batch revalidated those successes and reran the archived
attempts; original Hs cases were not changed.
The completed release was independently verified: all 2,880 packed Tp
grids match the raw solver outputs; all original Hs/calm/x/y arrays and
every existing website asset/scenario are unchanged. All 40 lakes passed
145-time-step, 14-day synthetic Hs/Tp NetCDF round-trip checks, including
values, masks, coordinates, timestamps and data version. This is a numeric
validation, not a real 14-day weather forecast or observational validation.
There are 111,326 missing Tp case-cell entries on positive-Hs cells, about
0.24% of 46,031,422 entries; the worst case is Lake Rototoa (1850), 5 m/s
from 90 degrees, about 7.9%. Missing Tp remains NaN and is never filled.

`build/release-v1.2/lookup.zip`: 204,688,196 bytes, SHA-256
`6c9dc8f5cc100d5ea42da3a5e525d26b911695227cdb71b4af39f5fb7a014382`.
`site-data.zip`: 262,430,978 bytes, SHA-256
`15e94d480e774b1a42eff612f9a333bf93f6eb45ad9dbff23406597e472e943e`.
The assembled site is 465,764,323 bytes, comfortably below 900 MB.
`data_release.json` pins v1.2.0. The website remains Hs-only with the same
0-3 m images; the numeric API now supports Tp using the default data URL.
Local verification details are in `build/release-v1.2/validation.json`.
Never publish a partial period library.
Release v1.2.0 is published and GitHub independently confirmed both uploaded
asset digests. Commit `5ba19d3` passed Tests `47729222313`; release workflow
`47729238926` successfully dispatched protected main, and Pages workflow
`47729250471` deployed successfully. The live manifest identifies all 40
lakes as TPS-enabled. The default public Python API and actual
`--include-tp` CLI/NetCDF export were verified against the local release.
The numeric period release did not add a Tp website layer.
See [regeneration](docs/REGENERATION.md) for exact commands and retry rules.

The 14-day benchmark (145 times including +336 h, 40 lakes, 5,800 grids)
measured 1.36-1.58 seconds for local lookups and 9.68 seconds for compressed
NetCDF export on a Ryzen 9 7900. Outputs in
`build/benchmark-14day-20261207/` are synthetic, not real forecasts; all were
verified. Provider latency and cold downloads were not measured.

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
