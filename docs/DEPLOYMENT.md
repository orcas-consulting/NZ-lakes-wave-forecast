# Deployment and releases

The GitHub repository contains code, documentation and tests, not the
large data. `data_release.json` pins the data release tag and SHA-256 of
`site-data.zip` and `lookup.zip`. The Pages workflow downloads those
release assets using the built-in GitHub token, checks both hashes, checks
archive paths and assembles `site/` plus `data/`, with a 900 MB guard.
The build derives `data/period-maxima.json` from the pinned release's
validated TPS provenance. It checks all 72 cases per lake and includes each
maximum and its count of unavailable cells. Rebuilding with a new data
release automatically updates the banner; do not hand-edit the summary.
It uploads a GitHub Pages artifact; the deployment must be enabled in the
repository Pages settings with GitHub Actions as its source.

GitHub Pages is static and publicly accessible even when its source
repository is private. GitHub Free organizations require a public
repository for Pages; do not change repository visibility without approval.
Private repositories may incur Actions charges, depending on plan.
The initial attempt to enable Pages while this repository was private returned
HTTP 422 because of the plan. The owner has since made the repository public
and selected GitHub Actions as the Pages source. Underlying bathymetry rights
still need review. The manually triggered Pages deployment succeeded.
Pages must be suitable under its terms: it is not intended for commercial
SaaS. The temporary Open-Meteo free API is explicitly non-commercial and
rate-limited; don't use it for commercial use. Ripple integration is not yet
implemented. Protected credentials must never be embedded in the website;
use an appropriate authenticated service when the actual Ripple API is known.

The `github-pages` environment permits deployments from `main`, not release
tags. A published release therefore dispatches this workflow on `main`;
only that branch builds and deploys the pinned data. Do not weaken the
environment protection to allow arbitrary tags. The release-dispatch job
alone receives `actions: write`; build/deploy retain their existing scopes.
The release tag and `main` must contain the corresponding data pin.

To publish a new dataset:

1. Reproduce or obtain and review the full SWAN case set. Never mix levels
   or source grids between cases.
2. With NumPy, netCDF4 and Pillow installed, run:

   ```powershell
   python -m pip install -e ".[data]"
   python tools\package_data.py --workspace E:\path\to\original-workspace --output build\release-v2 --version v2.0.0
   ```

3. The tool refuses an existing output directory, checks input hashes, case
   statuses, counts, maxima and scenario metadata, then generates and
   round-trips the per-lake lookup and packages matching site data. Record
   both ZIP checksums and sizes in `data_release.json`, commit and tag the
   matching code, upload the ZIPs to the corresponding GitHub Release, then
   publish it. A push before the release exists will fail the deployment
   workflow explicitly; the release-published event retries it.
   For a Tp-enabled release, add `--period-data build\period-runs-tps` after
   the complete TPS batch has passed. Partial batches are rejected; source,
   solver and period-output provenance is included in the site data.
4. Inspect the Actions test/deploy runs and open the deployed page; compare
   its `data/manifest.json` version and a few representative numeric/visual
   results with their source cases. If deployment is not enabled or fails,
   report the exact error; do not treat a successful code push as deployment.

For a local static check, extract both ZIPs into a copy of `site/`, preserving
their `data/` paths, then run `python -m http.server` in that copy. The site
requests Open-Meteo directly using CORS; no server or API key is required.
See [regeneration](REGENERATION.md) for original data and model creation.
