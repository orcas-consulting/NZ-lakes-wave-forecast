# Experimental lake SWAN cases

This is a research prototype, **not a boating or safety forecast**. Results
are uncalibrated stationary simulations using spatially uniform 10 m wind.
They do not model changing wind, gusts, shelter or currents, and cannot predict
transient wave growth. Bathymetry, shorelines, islands, lake levels and the
spectral/spatial resolution need scientific review. See
[LAKE_GRIDS_README.md](LAKE_GRIDS_README.md) for elevation data and licensing.

Start the local viewer from the project directory:

```powershell
python -u serve_swan.py
```

Open the printed URL and leave the terminal running. The server binds to
127.0.0.1, serves only viewer resources and case images/status, and has no
authentication; other users on this machine may still access it. The bundled
Leaflet library works locally; OpenStreetMap tiles and Open-Meteo forecasts
need internet access. The viewer automatically fetches a rolling seven days of hourly
wind on startup and whenever a lake is selected; manual case controls have
been removed. The browser requests the local server's
`/api/forecast?lake=<OBJECTID>` endpoint; the server looks up that lake's
coordinates and requests Open-Meteo directly. It does not proxy arbitrary
URLs. If the browser cannot reach the local server, reopen the current
printed URL; provider errors are reported separately. It uses nearest speed
and direction, not interpolation, and refuses wind speeds above 30 m/s or
missing results.
The map has an overlaid wave-height colour bar and a wind timeline along its
bottom. The provider is requested for 169 hourly timestamps beginning at the
current hour, covering 168 elapsed hours; the first
selected timestamp is the next available hour. Times are converted from UTC
instants to Pacific/Auckland in the browser, including daylight-saving changes.
The selected time includes its UTC offset. After fetching a forecast, the timeline plots every available hourly
wind speed; gaps are left for missing speeds. Arrows point in the direction
of wind travel every three hours and at the selected hour (when wind is
nonzero); the selected-hour readout gives the forecast **from** direction.
Scroll and click the chart, use the existing hour slider, or use previous/next to change
the selection. Times are Pacific/Auckland. On narrow
screens the chart and colour bar can be scrolled; the hour slider remains
available for keyboard navigation.
The map displays one arrow at the lake's inventory centre, labelled WIND and
pointing **toward** the direction the wind travels. It uses the actual forecast
direction; the wave lookup may be
rounded to a different direction. The arrow remains visible for nonzero
light winds rounded to analytic calm, but is omitted for exactly zero wind.
It is a wind indicator, not a modelled wave direction: the retained SWAN
outputs contain Hs and depth, not wave-direction fields.
Forecast retrieval time is shown, but the model issue time is not provided.
Each page keeps an in-memory cache per LINZ lake ID for five minutes.
Switching lakes reuses a fresh cached response; expired entries are fetched
again. The visible page checks for expiry every 15 seconds and on return
from a background tab, so upstream changes should appear within about five
minutes, not instantly. The Refresh forecast button bypasses the cache.
Concurrent requests for the same lake share one fetch; late responses cannot
replace a subsequently selected lake. A successful update preserves the
selected timestamp if it still exists. Failed updates explicitly label the
last fetched forecast and retry after five minutes, without resetting its
timestamp or presenting it as new. First-load errors show no old lake's data.
The cache is not persisted across page reloads. No fallback forecast provider
is used.

The visible safety notice states that these estimates are not for boating or
safety decisions and have not been validated against real measurements.
Circled information controls reveal lake/datum details, lookup assumptions,
source attribution/licences, and update/cache details. They open on hover or
click, support keyboard activation, and close with Escape.
The free [Open-Meteo API](https://open-meteo.com/en/terms) is for
non-commercial use and is subject to rate limits; confirm suitability or use
a licensed provider before commercial deployment. Credit Open-Meteo and
its data providers under CC BY 4.0. This is a temporary global forecast; the
user's finer-resolution forecast can replace it once its interface and terms
are available.

## Status and scope

On 5 December 2026 the user authorised estimates and inference for the
17 previously blocked lakes. All 40 inventory lakes now have a provisional
reference or grid-relative offset, and an assumed calm field. Some offsets
were inferred from the grid minimum and an independently published maximum
depth; they are **not observed water elevations** and can be materially wrong.
Benmore and Aviemore's >10 m checks were explicitly overridden with recorded
reviews, not disproved. The viewer shows a prominent uncertainty warning for
all 17 new scenarios and displays the individual qualification in Lake
details. Reload the viewer to pick up the new inventory and interface.
The per-lake evidence, figures, conflicts and contacts are recorded in
[DATA_ACCESS.md](DATA_ACCESS.md) and
`data/swan_models/provisional_levels_20261205.json`; the original inventory
is preserved as `data/swan_models/inventory_before_estimates_20261205.json`.

The 17 calm fields were checked against their masks and all PNGs verified.
Rotorua's 10 m/s from north case passed the numerical gate. A detached batch
for the remaining 1,223 nonzero cases was started on 5 December 2026:

```powershell
python -u swan_lakes.py batch --max-cases 1223 --max-seconds 604800 --case-timeout 300 *> 'data\swan_models\batch_estimated_20261205.log'
```

The batch completed with exit code 0: 1,223 new cases, no failures or
timeouts. All 1,224 nonzero cases for the 17 lakes have `validated` status;
their Hs arrays, recorded wet counts and maxima, input scenario levels and
2,448 PNGs were independently checked. All 40 lakes now have 2,880
numerically checked nonzero cases and 40 assumed calm fields. Convergence is
not scientific validation, and uncertain water levels remain a major caveat.

On 1 December 2026 the user requested the full remaining lookup, superseding
the earlier short-batch limit. A detached serial batch was started for all
1,603 then-missing nonzero-wind cases across the 23 ready lakes, with a
300-second solver timeout per case and seven-day overall safety limit:

```powershell
python -u swan_lakes.py batch --max-cases 1603 --max-seconds 604800 --case-timeout 300
```

Its output is retained in
`data/swan_models/batch_all_20261201_1357.log`. Do not start another batch
while one is running. **This batch has now completed successfully: 1,603 new
cases, zero failures or timeouts.** All 1,656 nonzero-wind cases for the 23
ready lakes now have numerically checked results. A separate final check
verified all Hs array sizes, wet-cell counts and maxima against status
metadata, plus all 3,312 palette3 PNG files. With 23 assumed calm fields,
all 1,679 lookup entries for those lakes are available. At that time the other
17 lakes were blocked. This does not establish accuracy against real measurements.

Existing cases are preserved; recorded numerical
failures, solver failures and timeouts are reported and the batch continues.
Unexpected setup/I/O errors still stop execution for inspection. Failed cases
are not published as usable results and are not automatically retried.
Successful images become available in the viewer on subsequent hour
selection. The historical coverage counts below describe the pre-batch
baseline, not the completed lookup.

`data/swan_models/inventory.json` lists 40 available lake polygons of at least
1 km². This is a practical screening threshold, not a prediction of boating
hazard; fetch, depth and wind also matter. National top-30 lakes without grids
are not included. Before the 5 December provisional estimates, 23 were ready,
15 lacked nonzero topographic elevations and two had a greater than 10 m
discrepancy between topographic water level and maximum bed elevation. The
latter is a review flag, not proof either dataset is wrong. The 1 km² screen
does not establish complete bathymetric coverage.

Taupō uses the published **356.9 m Moturiki 1953 scenario**, not a verified
mean. The original 22 other ready-lake levels are LINZ Topo elevations above mean sea
level, per the [data dictionary](https://docs.topo.linz.govt.nz/data-dictionary/tdd-class-lake_poly.html).
Their observation dates and precise vertical datums are unspecified. They are
provisionally treated as if they were NZVD2016 to match the national bed
grid, **without a verified datum transformation**. This approximation could
be materially wrong, especially for shallow or regulated lakes. A zero value
is treated as unknown by the automatic preparation, even though a real lake
could be at sea level. The 17 subsequent scenarios are described above. Obtain
datum-matched measured levels, their periods and uncertainty; see
[DATA_ACCESS.md](DATA_ACCESS.md).

Before the full batch on 1 December 2026, 53 nonzero-wind cases had passed the basic numerical
gate: one 10 m/s north case for each of the 23 provisional-ready lakes, the
other 11 directions at 10 m/s and all 12 directions at 5 m/s for Taupō,
and seven more Waikaremoana cases. The new Taupō cases each have 13
removed-point warnings and passed the numerical convergence gate at
98.39–99.71% against a 98% criterion.
Waikaremoana has 5 m/s from 120°, 180°, 210°, 270°, 300° and 330°, and
10 m/s from 0° and 330°. All eight have 31 removed-point warnings. Its
provisional reference is 582 m above unspecified mean sea level, treated
approximately as NZVD2016. These warnings and datum uncertainty require review.

At that pre-batch point, an assumed calm field was also available for each of the 23 ready lakes. Thus
76 of the 1,679 requested lookup entries have an available field; the other
1,603 nonzero-wind entries have no validated result. The 17 blocked lakes have
neither model cases nor assumed calm fields. This is not a complete lookup.
At one check on 1 December 2026, all 61 remaining Waikaremoana forecast hours
mapped to available fields (49 model cases and 12 assumed calm); forecasts
change and this coverage is not guaranteed. A subsequent Taupō check found
all 61 remaining hours mapped to available fields (48 model and 13 calm);
this is likewise a snapshot, not a coverage guarantee.

## Running and reviewing

Requires the Windows installation `C:\Program Files\swan\swan.exe`, plus
Python with NumPy, netCDF4, Matplotlib, Pillow and pyproj. This installation
reports SWAN **40.91ABC**. The requested cases are speeds 0, 5, 10, 15, 20,
25 and 30 m/s, and wind **from** true north clockwise every 30°. Calm is
represented once per ready lake by an assumed zero-wave field, not a SWAN
run. It sets Hs to zero on known bed-grid cells strictly below the provisional
level; dry and unknown cells remain masked. It assumes no residual waves.
Forecast speeds below 2.5 m/s round to calm, even when wind is nonzero; the
viewer flags this approximation. No results are substituted for missing or
failed nonzero-wind runs.

Historical zero-wind SWAN attempts are preserved but not used by the viewer:
Taupō timed out after 100 s, with 13.62% of wet points meeting the 98%
criterion at iteration 26; Waikaremoana passed the numerical gate with zero
Hs. SWAN 40.91ABC reports a minimum-wind parameter of 1 m/s. Do not equate
the assumed calm field with either a physical prediction or a solver result.

```powershell
# Run one case; existing directories are not overwritten.
python swan_lakes.py run --lake 60683 --speed 10 --direction 30 --timeout 180

# Resumable, single-process bounded batch; existing case directories skipped.
python swan_lakes.py batch --max-cases 10 --max-seconds 360 --case-timeout 100

# Optionally focus a bounded batch on a single lake.
python swan_lakes.py batch --lake 60683 --max-cases 10 --max-seconds 360

# Recheck a normally completed case whose numerical quality check failed,
# after diagnosing the cause. Never use this to hide a model failure.
python swan_lakes.py validate --lake 425 --speed 10 --direction 0

# Preserve a failed attempt and retry it in a new case directory.
python swan_lakes.py retry --lake 60683 --speed 10 --direction 300 --timeout 100

# Create missing assumed-calm fields for ready lakes; never invokes SWAN.
python swan_lakes.py calm

# Add palette4 images to previously validated cases, preserving old images.
python swan_lakes.py render

# After obtaining a real datum-matched level, record its value and source.
# Replace the placeholder values; the exact bed-grid datum must be supplied.
python swan_lakes.py set-level --lake OBJECTID --level VALUE --datum NZVD2016 --source SOURCE_URL --qualification "Observation period and uncertainty"

python -m unittest -v test_swan_lakes test_serve_swan
```

Do not run two batches concurrently. The batch prioritizes 10, 15, 5, 20, 25,
then 30 m/s, iterating direction and then lake; `run` and `retry` reject
zero wind. `--max-cases` and
`--max-seconds` bound new work; individual SWAN calls are also timed out.
The batch will not start a case unless at least `--case-timeout` seconds
remain. Postprocessing and shutdown can slightly exceed the wall-time budget.
Existing case directories, including failures and timeouts, are skipped and
retained for inspection; `retry` renames an unsuccessful case to an
`.attemptN` directory before creating a new one. Do not delete attempts.
The inventory is generated once with `python swan_lakes.py prepare` and is
not overwritten automatically. When correcting levels or inputs, preserve
the old inventory/cases separately and regenerate consistently; never mix
cases from different levels. `set-level` refuses to change a lake with
existing case folders and checks the input grid hash. It requires the exact
bed datum unless `--approximate-datum` explicitly records an unverified
assumption. The >10 m discrepancy remains blocked unless an explicit
`--discrepancy-review` is recorded. An approximation or override requires
`--uncertainty high` or `--uncertainty very_high`, which shows the viewer warning. Record the measurement
period, source and uncertainty in the qualification; this command does not
verify the source itself.

Per case, `INPUT` and `bottom.txt` are SWAN inputs; `case.json` contains the
lake, wind, reference level, SHA-256 of input grid and assumptions; `PRINT`,
`stdout.txt`, `norm_end`, `hs.txt` and `depth.txt` preserve the solver output.
New nonzero cases also write `tp.txt` using SWAN `TPS`, the smoothed
relative spectral peak period in seconds. It is undefined on zero-wave
cells. Historic cases did not save periods; their separate TPS reruns and
numeric API are documented in [regeneration](REGENERATION.md) and
[numeric model](MODEL.md).
`status.json` records completion and checks. `hs_preview_palette4.png` is a
labelled NZTM figure and `hs_overlay_palette4.png` is the transparent Web
Mercator map image; both use the same fixed 0–3 m Hs scale, with higher
values clipped in colour only. The colour position is `sqrt(Hs / 3)`, providing more
distinction at small heights while keeping the same mapping for every case.
The viewer legend and preview colourbar label every 0.25 m, with ticks spaced
according to this nonlinear mapping. The shared [swan_palette.json](swan_palette.json) contains
colour stops sampled from the user's reference image, ordered from dark blue
at low values through teal, green, yellow/orange and red to purple at high
values; the viewer legend uses the same stops. Original images and the prior
linear `palette2` and 0–4 m `palette3` images are retained. Case folders are
`data/swan_models/<LINZ OBJECTID>/u<speed>_d<direction>/`. Only status
`validated` is displayed for nonzero winds: this means **basic numerical
checks passed**, not scientific validation or fitness for safety decisions.
The separate `calm_analytic` folder contains its own `case.json`, `hs.txt`,
`status.json` (`analytic_calm`) and palette4 images. It does not replace
historical `u00_d000` files. Existing output is not overwritten; `render`
skips complete palette4 pairs and rejects partial pairs for manual review.

The script requires normal termination, no reported SWAN errors, the last
reported iteration to meet SWAN's printed convergence threshold, 40,000
finite output entries, valid wet cells, and output depths consistent with
input within printed precision and 1 mm interpolation tolerance. It records
the number of removed-point warnings. Inspect `PRINT`: SWAN may remove
isolated or one-dimensional wet connections, changing effective geometry.
Passing these checks does not establish accuracy or validate the wind/bed.

The input bed is `reference level - positive-up elevation`, with `SET level=0`,
positive-down BOTTOM, positive-up water level, and no vertical transformation.
SWAN grid points are the 200-by-200 input **cell centres**, not the outer
edges; 199 meshes per direction. x increases east, y north, and north-to-south
input uses `READINP ... idla=1`. Coordinates are translated to a local origin;
the original NZTM offset and spacings are in the case metadata. `SET nor`
is calculated from the projected true-north direction at the lake midpoint,
so `SET NAUTICAL` winds are from true north rather than grid north. Unknown
grid cells are SWAN exceptions: they may represent missing water rather than
land, and can artificially interrupt wave propagation. Above-level cells dry.
Taupō's polygon-clipped land/bathymetry grid may include land.

The spectral grid uses 36 directions and 31 frequencies spanning 0.04–2 Hz,
GEN3 WESTH and SWAN 40.91ABC defaults otherwise, with no supplied incoming
boundary spectrum. SWAN's print file reports bottom friction off, breaking on,
triads off and a **1025 kg/m³ water density** (its seawater default, not fresh
water). The effect of these choices, shore boundaries, the 200-point grid and
model version needs sensitivity testing; before further production, select
and document freshwater physics and regenerate cases consistently. Do not
equate converged stationary calculations with verified real-world conditions.
