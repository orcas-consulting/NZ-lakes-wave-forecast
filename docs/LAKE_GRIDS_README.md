# Lake grids and map

Open the local map at the address printed by this command, run from the project
folder in PowerShell:

```powershell
python -u -m http.server 0 --bind 127.0.0.1 --directory data\lake_grids_refined
```

Keep the terminal open while using the map. Leaflet, the lake grids and the
overlays are local; the OpenStreetMap basemap needs an internet connection.
Click a lake name to zoom to it. Search and filters can show available grids or
the national top 30. Each available lake has links to a preview PNG, a NetCDF
grid and a CSV grid. Colours are scaled independently for each lake.

## What the grids contain

The 58 available grids cover 54 named LINZ lake polygons and four unnamed
polygons. Ten of the 30 largest named polygons have no available grid here;
their orange outlines indicate a data gap, not zero depth.
The list is ranked by LINZ polygon area, includes reservoirs and lagoons, and
does not replace missing lakes with smaller ones. Other bathymetry may exist:
see [DATA_ACCESS.md](DATA_ACCESS.md).

Each grid has **200 rows and 200 columns**, not 200 m cells. Its extent is the
LINZ polygon bounding box; cell dimensions therefore vary with the lake and
may differ in the two directions. Values are positive-up **model elevation in
metres**, not water depth. Most grids use NZVD2016 (EPSG:7839); Taupō uses
Moturiki 1953. No conversion between vertical datums has been applied. The
horizontal CRS is NZTM2000 (EPSG:2193). A referenced lake water level in the
same datum would be needed to calculate depth.

For the national DEM, values are means of the classified 8 m cell centres in each grid cell.
Where a target cell is finer than the original 8 m raster and contains no
source centre, its centre may instead take the value of the original 8 m pixel
covering it. This nearest-footprint resampling does not increase the source
resolution or extrapolate beyond known pixel footprints. Missing cells remain
`NaN`; they can be outside the lake or outside the classified source coverage.
Grids should be checked for gaps and shoreline suitability before modelling.

Taupō instead uses Hayward's 50 m-spaced combined bathymetry/land model.
Grid values average source centres inside the LINZ lake polygon. Some may
represent land or be above water; there is no lake-bed source mask. Missing
cells remain `NaN`. Shorelines and model dates can differ. The paper's 356.9 m
Moturiki 1953 water level is a model scenario, not an established mean level.
See [Taupō data provenance](data/taupo_hayward_2022/README.md).

NetCDF files contain x and y centre coordinates, CRS, elevations,
`source_cell_count` and `grid_method` (0 no data, 1 source-centre mean,
2 nearest source-pixel footprint). The CSV contains only the 200-by-200
elevation array, with north-to-south rows and west-to-east columns; use the
NetCDF file for georeferencing. The `inventory.json` provides lake names,
LINZ IDs, bounds, counts, ranking and output filenames.

Source: Pearson et al., [New Zealand 8 m Nationwide Hydrologically Conditioned
DEM](https://doi.org/10.5281/zenodo.16734446), CC BY-SA 4.0; LINZ NZ Lake
Polygons (Topo, 1:50k), CC BY 4.0; Taupō model: Hayward,
[figure dataset](https://doi.org/10.5281/zenodo.6867585), CC BY 4.0, with
underlying third-party rights to be confirmed. The DEMs are processed rasters,
not original soundings. The bundled Leaflet licence is in the map's `vendor`
folder.

## Preparing for SWAN

For each lake choose and record a representative measured mean lake level
`L_ref` in the **same vertical datum as its bed elevations**. With bed
elevation `z` positive up, a positive-down SWAN bottom grid referenced to
that level is `L_ref - z`. At the reference level the water level is zero.
For a different level `L(t)`, supply `L(t) - L_ref` as the positive-up water
level; total depth is then `L(t) - z`. Never subtract NZVD2016 levels from
Moturiki 1953 elevations without a documented transformation.

Per the [SWAN input documentation](https://swanmodel.sourceforge.io/online_doc/swanuse/node26.html),
BOTTOM is positive down and WLEV is positive up relative to the same datum;
BOTTOM is stationary and WLEV may vary. These grids are **not yet SWAN input
files or a validated SWAN model**. Choose a representative water-level record
and its period, address missing cells, islands and shoreline, translate large
NZTM coordinates if needed, and check grid orientation, point spacing, mesh
counts, boundary conditions and wind forcing. A 200-by-200 grid is a starting
point, not proof of adequate spatial resolution.
