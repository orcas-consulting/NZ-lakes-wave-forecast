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
  preview separately; only asset and source-document paths differ.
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

## Current peak-period regeneration

The owner explicitly selected **smoothed spectral peak period, SWAN TPS**,
and authorised regenerating all 40 lakes. Original cases contain no periods
or spectra; do not manufacture Tp from Hs. TPS is undefined for calm or
zero-Hs cells, represented by NaN. The existing published data are Hs-only;
the API rejects a Tp request until a complete Tp-enabled release is supplied.
No Tp layer was requested for the website.

A real Taupo `60683/u05_d000` rerun passed in 45.14 seconds, reproduced
original Hs and depth exactly, and returned TPS 0.6444-3.067 seconds.
The full 2,880-case batch is running detached in PowerShell session **2274**,
four workers with `OMP_NUM_THREADS=1`. Its output is
`build/period-runs-tps/`; `summary.json` tracks progress and `run.lock`
records the runner PID. Do not launch another batch against that directory.
Historic solver runtime suggests approximately seven hours at four workers,
not a guaranteed completion time.

An initial batch in session 2235 was stopped after discovering that SWAN
can report its -9 TPS exception on cells with positive Hs (two cells in
Taupo `u05_d030`, Hs 0.008165-0.008527 m). The original all-positive-period
check was too strict. These cells now remain NaN, with explicit
`unavailable_tp_cells` counts in case status, console output and provenance;
zero or other invalid period values are still rejected. Tp and Hs masks can
differ. Nine rejected and four interrupted generated attempts were preserved
in `build/period-runs-tps-attempts-20261207/`; 53 successful cases were kept.
The replacement batch revalidates those successes and reruns the archived
attempts; original Hs cases were not changed.
At 2026-12-06 17:26 UTC (7 December NZDT), the replacement batch had
137/2,880 validated cases, zero failures and 59 reported unavailable TPS
cells. Progress remains in `build/period-runs-tps/summary.json`; this is not
a complete period dataset yet. Actual rerun, packaging and NetCDF checks
confirmed the two missing TPS cells in `u05_d030` while preserving all Hs.

On successful completion, the same detached command automatically packages
`build/release-v1.2/` using `--period-data` and version `v1.2.0`.
It does **not** upload or publish this release. Next agent: inspect the final
summary, verify all period cubes/masks and original Hs identity, measure
asset/site sizes, then publish checksum-pinned assets using
[deployment](docs/DEPLOYMENT.md). Never publish a partial period library.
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
