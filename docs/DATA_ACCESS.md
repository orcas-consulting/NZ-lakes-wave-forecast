# Lake bathymetry: access and contact actions

Research date: 1 December 2026. This is a starting inventory, not an
exhaustive list of New Zealand lakes. No requests have been sent.

## Water levels and forecast access for SWAN

The provisional SWAN models require dated representative water levels in
the same vertical datum as each bed grid. Ask the relevant regional councils,
hydro operators or LINZ for lake-level observations, long-term reference
periods, datum identifiers and transformations. LINZ Topo lake elevations
are described as above mean sea level but their precise datum and date are
not established in the accessed dictionary; they have been used only as
explicitly uncertain approximations. On 5 December 2026 the user authorised
inference where necessary. All 17 previously blocked lakes now have
exploratory levels or grid-relative offsets, as detailed below; none is a
current level. See [SWAN_README.md](SWAN_README.md).

### Provisional scenarios added (5 December 2026)

The complete machine-readable source, qualification and uncertainty for each
scenario is in `data/swan_models/provisional_levels_20261205.json` and the
active SWAN inventory. **A depth-inferred offset is not an estimate of actual
surface elevation:** it is the minimum 200-by-200 bed elevation plus a
published maximum depth. This forces the grid's maximum model depth to agree
with that external number, assuming the grid captured the deepest point and
the lake geometry and level are comparable. These assumptions can be wrong,
especially for shallow or highly variable lakes. Values are applied
numerically against NZVD2016 grid elevations without a verified datum
transformation; the true reasons for conflicts remain unknown.

| Lake, OBJECTID | Scenario (m) | Basis and principal uncertainty |
| --- | ---: | --- |
| Ellesmere / Te Waihora, 60680 | -1.25 | Grid-relative offset from published 2.1 m maximum depth. Published 2 m surface would instead imply 5.35 m maximum grid depth; 16.5% of finite cells are dry at the chosen offset. Very uncertain. |
| Rotorua, 1530 | 280 | Published elevation, unknown datum/date. |
| Wairarapa, 274 | -0.08 | Grid-relative offset from published 2.5 m maximum depth. Very uncertain. |
| Benmore, 307 | 362 | LINZ Topo; datum unspecified, and the 29.07 m highest-bed discrepancy and 118.94 m implied maximum depth versus a published 90 m require investigation. Very uncertain. |
| Rotoiti (Bay of Plenty), 310 | 279 | Published elevation, unknown datum/date. |
| Aviemore, 277 | 269 | LINZ Topo; 34.79 m highest-bed discrepancy, unverified datum and variable operating level. Very uncertain. |
| Rotoroa (Nelson Lakes), 60501 | 447.34 | Grid-relative offset from published 145 m maximum depth. Very uncertain; distinguish from other Rotoroa lakes. |
| Ōkataina, 60649 | 309.1 | GNS report table 3.4, historic mean autumn stage 1953–2005, gauge 15309; datum unverified and lake level varies. |
| Whangape, 60610 | 3.73 | Grid-relative offset from published 2.7 m maximum depth. Published 5 m surface is inconsistent with this offset. Very uncertain. |
| Rotoehu, 60479 | 295 | Published elevation, unknown datum/date. |
| Forsyth / Wairewa, 284 | 0 | Published approximate surface elevation; datum/date unverified and level varies. Very uncertain. |
| Waahi, 505 | 7.17 | Grid-relative offset from published 5 m maximum depth. Very uncertain. |
| Ōkareka, 1622 | 353.6 | GNS report table 3.4, historic mean autumn stage 1966–2005, gauge 15307; datum unverified. |
| Tūtira, 1616 | 154.63 | Grid-relative offset from published 42 m maximum depth. Published 150 m surface conflicts with the grid and would dry 17.2% of finite cells. Very uncertain. |
| Tikitapu, 1804 | 417.3 | GNS report table 3.4, historic mean autumn stage 1972–2005, gauge 15347; datum unverified. |
| Humuhumu, 1626 | 44.76 | Grid-relative offset from LAWA/Northland Regional Council's published 15.2 m maximum depth; 7.2% of finite cells dry. Very uncertain. |
| Pupuke, 1848 | 5.29 | Grid-relative offset from published 57 m maximum depth. Very uncertain. |

[GNS Science report 2015/108, table 3.4](https://www.boprc.govt.nz/media/670484/nitrogen-discharge-from-the-groundwater-system-to-lakes-and-streams-in-the-greater-lake-tarawera-catchment.pdf)
attributes the historical autumn stages to Environment Bay of Plenty (2007).
The table gives periods and gauge IDs but does not establish a transformation
to the DEM datum. Other links and calculations are recorded with each entry
in the JSON file. The 10 m review gate for Benmore and Aviemore was explicitly
overridden with a recorded explanation, not silently removed. These cases
remain especially questionable until checked with the data owner.

All 17 calm masks were checked against their grid and level and both PNGs
verified; calm is an assumption, not a SWAN simulation. All 1,224 nonzero
cases for these lakes have passed numerical checks, but those checks do not
validate the input levels or wave predictions. See
[SWAN_README.md](SWAN_README.md) for status.

### Initial investigation before the provisional scenarios (5 December 2026)

The exclusions are 15 lakes with no usable nonzero LINZ Topo level and two
reservoirs with a level-to-highest-bed discrepancy above the existing 10 m
review threshold. Zero was treated as unknown, not as proof that the lake
surface is at sea level. The following notes describe the earlier investigation,
before the scenarios above were added.

| Lake, LINZ OBJECTID | Evidence and provisional next step |
| --- | --- |
| Rotorua, 1530 | [Wikipedia](https://en.wikipedia.org/wiki/Lake_Rotorua) reports a surface elevation of 280 m, citing Lowe and Green (1987), *Inland waters of New Zealand*, pp. 471–474; the primary publication was not checked and datum, observation date and representativeness are not established. The NZVD2016 bed grid ranges 239.32–279.25 m, so a 280 m **illustrative candidate**, treated as if NZVD2016, gives 0.75–40.68 m depths on finite cells. Seek a Bay of Plenty Regional Council level record and transformation before adopting it. |
| Rotoiti (Bay of Plenty), 310 | [Wikipedia](https://en.wikipedia.org/wiki/Lake_Rotoiti_(Bay_of_Plenty)) reports 279 m, also citing Lowe and Green (1987); primary source, datum and date not verified. The NZVD2016 bed grid ranges 180.05–274.79 m, so 279 m is an illustrative, datum-unverified candidate with 4.21–98.95 m depths on finite cells. Lake Rotoiti in Tasman is a different lake. Obtain council observations and datum details. |
| Benmore, 307 | The existing LINZ Topo value is 362 m above unspecified mean sea level; the highest finite NZVD2016 bed cell is 332.93 m, a 29.07 m difference. [Wikipedia](https://en.wikipedia.org/wiki/Lake_Benmore) also reports 362 m and a 90 m maximum depth, but these are not verified datum-matched observations. Treating 362 m as NZVD2016 gives a maximum depth of 118.94 m from this grid, a notable discrepancy against that secondary depth figure. Compare source survey elevations, coverage, reservoir operating levels and conversion with the operator before unblocking. |
| Aviemore, 277 | Existing Topo level 269 m above unspecified mean sea level; maximum finite NZVD2016 bed elevation 234.21 m, difference 34.79 m. [Wikipedia](https://en.wikipedia.org/wiki/Lake_Aviemore) lists 268 m but does not establish its datum or a measurement period. Verify original reservoir survey and operational levels with the operator; neither value resolves the grid discrepancy. |

The remaining excluded lakes are Ellesmere / Te Waihora (60680), Wairarapa
(274), Rotoroa (60501), Ōkataina (60649), Whangape (60610), Rotoehu (60479),
Forsyth / Wairewa (284), Waahi (505), Ōkareka (1622), Tūtira (1616),
Tikitapu (1804), Humuhumu (1626) and Pupuke (1848). No independently sourced,
datum-matched representative level has yet been confirmed for them.
In particular, shallow/coastal lakes and regulated reservoirs need their
actual level variability considered; a constant offset can substantially
change shallow depths and wet/dry connectivity.

Contact the relevant regional council monitoring teams and, for the Waitaki
reservoirs, the operator: request raw lake-level time series, gauge zero,
vertical datum and transformation to NZVD2016, quality flags, measurement
period, and reservoir operating rules. Compare the derived reference level
and plausible low/high levels with the original lake survey datum and grid
coverage. Highest finite bed cells are **not a water-level observation**:
shoreline bathymetry may be missing, interpolated, or from a different
survey/shoreline, and a 10 m discrepancy is a review flag, not proof of error.
The attempted hostnames `hydro.boprc.govt.nz` and `hydro.ecan.govt.nz` did
not resolve on 5 December 2026; no gauge data or current level was retrieved.

[Open-Meteo](https://open-meteo.com/en/terms) allows its free API only for
non-commercial use, with rate limits and CC BY 4.0 attribution. No login is
needed for the tested free request. A paid licence/provider is needed for
commercial deployment; the user's intended deployment is not yet confirmed.

## Open download: national modelled grid

The [8 m hydrologically conditioned DEM](https://doi.org/10.5281/zenodo.16734446)
is openly downloadable without a login. It incorporates measured bed
elevations for 57 lakes but the delivered DEM is a processed raster, not raw
point-cloud soundings. The elevation archive is 25.5 GB. Download and extraction
status and checksums are recorded in [AGENTS.md](AGENTS.md).

The LINZ largest-30 ranking includes 11 polygons with no lake-classified cells
in this DEM: Taupō, Poteriteri, Brunner / Moana, Waikare, Monowai,
McKerrow / Whakatipu Waitai, Dunstan, Mahinerangi, Rotoaira, Kaniere and
Sumner. This does **not** prove that bathymetry is unavailable elsewhere.
Prioritise those lakes when requesting original soundings or grids; ask for
licensing and a dated water level in the same vertical datum if actual depth
is needed.

## Lake Taupō: numerical DEM found

[Hayward's 2022 figure data](https://doi.org/10.5281/zenodo.6867585) is an
open, CC BY 4.0 Zenodo record with XYZ elevation grids in `python_figures.zip`.
The 50 m-spaced `DEM/smallDEM.xyz` covers the entire LINZ Taupō shoreline
bounding box and surrounding land. Its lake-polygon points include bed
elevations, but it is a **processed model**, not original survey soundings.
Additional 5 m-spaced files cover specific shoreline areas. Copies and details
are in `data/taupo_hayward_2022/`; the local map now displays a separate
200-by-200 Taupō model grid with its Moturiki 1953 datum identified.

The [associated paper](https://doi.org/10.5194/nhess-23-955-2023) states
NZTM/NZGD2000 horizontal coordinates and Moturiki 1953 vertical datum. It
combined a bathymetric model with Waikato Regional Council foreshore/land
LiDAR. The model used a lake level of 356.9 m in that datum, a scenario
assumption, **not** a current measured water level. Do not mix these heights
directly with the NZVD2016 national grid. The paper credits Sanjay Wadhwa and
NIWA/MBIE contract C01X1005 for the underlying bathymetric model. The Zenodo
record's licence does not by itself establish the rights to all underlying
third-party datasets: confirm reuse and attribution before redistribution.

For original Taupō soundings or the best-resolution model, contact
[NIWA / Earth Sciences NZ](https://niwa.co.nz/contact-us)
(enquiries@earthsciences.nz), referencing Wadhwa and contract C01X1005.
Ask the [paper's corresponding author](https://nhess.copernicus.org/articles/23/955/2023/)
Matthew Hayward (m.hayward@auckland.ac.nz, as listed in the 2023 paper) for
survey provenance, interpolation, uncertainty, source date, exact datum,
permitted reuse, and any higher-resolution files. Ask about iwi data
sovereignty and consent. No request has been sent.

## High-priority requests

| Organisation and source | Lakes / evidence | What to ask for |
| --- | --- | --- |
| [Earth Sciences NZ / NIWA](https://niwa.co.nz/contact-us), enquiries@earthsciences.nz | [NZ Lakes Bathymetry catalogue](https://dc.niwa.co.nz/niwa_dc/srv/api/records/f22c5512-6905-40e7-b91f-b7754f44da14), digitized historical chart isobath labels; catalogue hostname did not resolve here. | Ask for the complete national vector **isobath line** layer, depth attributes, lake names, lake outlines, source chart dates, vertical datum and licence. Request survey soundings where available. Do not assume the labels themselves are contour geometry. |
| [NIWA](https://niwa.co.nz/contact-us), enquiries@earthsciences.nz | [Lake Wānaka 2024 multibeam](https://niwa.co.nz/news/lake-wanaka-mapped-exquisite-detail). | Request original cleaned georeferenced XYZ soundings and the full-resolution bathymetric grid, survey report, uncertainties, water-level corrections, datums and permitted uses. |
| [Northland Regional Council](https://www.nrc.govt.nz/) or [NIWA](https://niwa.co.nz/contact-us) | [25 Northland dune-lake surveys](https://niwa.co.nz/lakes/freshwater-update/freshwater-update-66-july-2015/lakebeds-mapped-northland). | Ask for the lake list, hydro-acoustic point soundings, bathymetry GIS layers, survey dates and permissions. |
| [GNS Science](https://www.gns.cri.nz/contact-us/) or spatialdata@gns.cri.nz | [Rotorua Lakes map collection](https://www.gns.cri.nz/data-and-resources/rotorua-lakes-map-collection/): Rotorua, Rotoiti, Rotomahana, Tarawera and Rotomā. | Request original multibeam soundings or numerical grids, not only illustrated maps; ask about access, reuse, datum, grid resolution and attribution. |
| [University of Otago](https://www.otago.ac.nz/) / authors of [Hughes et al. (2024)](https://doi.org/10.1016/j.geomorph.2024.109359) | High-resolution South Island lake bathymetry; the paper identifies Rotoroa, Rotoiti and Mapourika. | Ask authors Katie E. Hughes, Sean J. Fitzsimons and Jamie D. Howarth for survey points and gridded bathymetry, lake coverage and reuse terms. Access status of data not verified. |

## Logins, orders and supplementary maps

- [GNS online shop](https://shop.gns.cri.nz/rl-rotorua-pdf/) lists the Rotorua
  map PDF at $0. Other lake maps are listed in the
  [collection](https://www.gns.cri.nz/data-and-resources/rotorua-lakes-map-collection/).
  Checkout or registration requirements were **not tested**. PDFs are map
  products, not a substitute for numerical bathymetry.
- [NIWA lake charts](https://niwa.co.nz/coasts/charts) lists many historical
  lake charts, normally $15 each; contact NIWA to order and check availability.
  Some are listed as sold out. Charts may require digitization and do not
  establish the availability of original soundings.
- [LINZ Data Service](https://data.linz.govt.nz/) and
  [OpenTopography](https://portal.opentopography.org/datasets?loc=New%20Zealand)
  are useful for lake outlines, neighbouring terrain and potentially local
  bathymetric surveys. Sign-in or an API key may be needed for some services;
  exact requirements depend on the dataset. Ordinary land LiDAR often does not
  measure the submerged lake bed.
- [Bay of Plenty Regional Council](https://www.boprc.govt.nz/contact-us/)
  offers a geospatial-enquiry option. Ask about regional lake surveys and
  ownership or iwi permissions. Coverage and data access are unconfirmed.
- Historical GNS scan resources for Lake Te Anau and Lake Wakatipu are
  accessible via the [NZ data catalogue](https://catalogue.data.govt.nz/api/3/action/package_search?q=bathymetry%20lake).
  The originals are large TIFF map images, not numerical depth grids; their
  reuse terms and source survey data should be checked with GNS.

## Suggested wording

> I am developing numerical models of New Zealand lakes. Could you provide the
> cleaned georeferenced bathymetric XYZ soundings or point cloud, along with
> any grids and outlines, survey dates and methods, horizontal CRS, vertical
> datum and water-level reference, units and depth sign, uncertainty, source
> metadata, and the licence or permissions for modelling and redistribution?
> Please also advise whether there are relevant iwi or other data-sovereignty
> requirements.
