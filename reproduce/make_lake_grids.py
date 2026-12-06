"""Build 200 by 200 lake-elevation grids and a geographically correct map."""

import gzip
import hashlib
import itertools
import json
import shutil
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path as PolygonPath
import netCDF4
import numpy as np
from PIL import Image
from pyproj import CRS, Transformer
from scipy.spatial import cKDTree

from export_lake_xyz import output_name


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUT = DATA / "lake_grids_refined"
LEAFLET = ROOT / "vendor" / "leaflet"
N = 200
CRS_NZTM = CRS.from_epsg(2193)
CRS_WEB = CRS.from_epsg(3857)
TO_WEB = Transformer.from_crs(CRS_NZTM, CRS_WEB, always_xy=True)
FROM_WEB = Transformer.from_crs(CRS_WEB, CRS_NZTM, always_xy=True)
TO_LONLAT = Transformer.from_crs(CRS_NZTM, 4326, always_xy=True)
WEB_TO_LONLAT = Transformer.from_crs(CRS_WEB, 4326, always_xy=True)
COLORMAP = plt.get_cmap("viridis").copy()
COLORMAP.set_bad((0, 0, 0, 0))


def lake_bounds(rings):
    vertices = np.concatenate([np.asarray(ring, dtype=np.float64) for ring in rings])
    return (float(vertices[:, 0].min()), float(vertices[:, 1].min()),
            float(vertices[:, 0].max()), float(vertices[:, 1].max()))


def accumulate(xyz, bounds, sums, counts):
    xmin, ymin, xmax, ymax = bounds
    if not np.all(np.isfinite(xyz)):
        raise ValueError("Non-finite source coordinates or elevations")
    cols = np.floor((xyz[:, 0] - xmin) * N / (xmax - xmin)).astype(np.int64)
    rows = np.floor((ymax - xyz[:, 1]) * N / (ymax - ymin)).astype(np.int64)
    # A point exactly on the lower or right extent belongs to the last cell.
    cols[xyz[:, 0] == xmax] = N - 1
    rows[xyz[:, 1] == ymin] = N - 1
    if np.any((cols < 0) | (cols >= N) | (rows < 0) | (rows >= N)):
        raise ValueError("Assigned lake points lie outside the shoreline bounds")
    flat = rows * N + cols
    counts += np.bincount(flat, minlength=N * N)
    sums += np.bincount(flat, weights=xyz[:, 2], minlength=N * N)


def grid_csv(path, expected_count, bounds):
    sums = np.zeros(N * N, dtype=np.float64)
    counts = np.zeros(N * N, dtype=np.int64)
    xmin, ymin, xmax, ymax = bounds
    use_footprints = min((xmax - xmin) / N, (ymax - ymin) / N) < 8
    samples = []
    with gzip.open(path, "rt", encoding="ascii") as file:
        if file.readline().strip() != "easting_m,northing_m,ground_elevation_m":
            raise ValueError(f"Unexpected XYZ header: {path}")
        while True:
            lines = list(itertools.islice(file, 200000))
            if not lines:
                break
            xyz = np.loadtxt(lines, delimiter=",", ndmin=2)
            if xyz.shape[1] != 3:
                raise ValueError(f"Unexpected XYZ columns: {path}")
            accumulate(xyz, bounds, sums, counts)
            if use_footprints:
                samples.append(xyz)
    if counts.sum() != expected_count:
        raise ValueError(f"Incomplete or duplicated source file {path}: {counts.sum()} != {expected_count}")
    grid = np.full(N * N, np.nan, dtype=np.float64)
    np.divide(sums, counts, out=grid, where=counts > 0)
    method = np.where(counts > 0, 1, 0).astype(np.uint8)
    if use_footprints:
        fill_footprints(grid, method, np.concatenate(samples), bounds)
    return grid.reshape(N, N), counts.reshape(N, N), method.reshape(N, N)


def fill_footprints(grid, method, samples, bounds):
    xmin, ymin, xmax, ymax = bounds
    missing = np.flatnonzero(method == 0)
    rows, cols = np.divmod(missing, N)
    targets = np.column_stack((xmin + (cols + 0.5) * (xmax - xmin) / N,
                               ymax - (rows + 0.5) * (ymax - ymin) / N))
    k = min(4, len(samples))
    _, indices = cKDTree(samples[:, :2]).query(targets, k=k, distance_upper_bound=8 / np.sqrt(2) + 1e-7)
    if k == 1:
        indices = indices[:, None]
    valid = indices < len(samples)
    safe = np.minimum(indices, len(samples) - 1)
    within = valid & np.all(np.abs(samples[safe, :2] - targets[:, None, :]) <= 4.0 + 1e-7, axis=2)
    covered = np.any(within, axis=1)
    choices = np.argmax(within[covered], axis=1)
    chosen_samples = safe[covered, choices]
    grid[missing[covered]] = samples[chosen_samples, 2]
    method[missing[covered]] = 2


def write_netcdf(path, grid, counts, method, bounds, attrs, expected_count, taupo=False):
    xmin, ymin, xmax, ymax = bounds
    dx, dy = (xmax - xmin) / N, (ymax - ymin) / N
    with netCDF4.Dataset(path, "w", format="NETCDF4") as ds:
        ds.createDimension("y", N)
        ds.createDimension("x", N)
        x = ds.createVariable("x", "f8", ("x",))
        y = ds.createVariable("y", "f8", ("y",))
        x[:] = xmin + (np.arange(N) + 0.5) * dx
        y[:] = ymax - (np.arange(N) + 0.5) * dy
        x.standard_name, x.units, x.axis = "projection_x_coordinate", "m", "X"
        y.standard_name, y.units, y.axis = "projection_y_coordinate", "m", "Y"
        crs = ds.createVariable("crs", "i4")
        for key, value in CRS_NZTM.to_cf().items():
            crs.setncattr(key, value)
        crs.spatial_ref = CRS_NZTM.to_wkt()
        elevation = ds.createVariable("ground_elevation", "f8", ("y", "x"), fill_value=np.nan, zlib=True)
        elevation[:] = grid
        elevation.units = "m"
        elevation.long_name = "Mean model ground elevation" if taupo else "Mean lake-classified ground elevation"
        elevation.grid_mapping = "crs"
        elevation.vertical_datum = "Moturiki 1953" if taupo else "EPSG:7839 (NZVD2016 height)"
        elevation.positive = "up"
        count = ds.createVariable("source_cell_count", "i4", ("y", "x"), zlib=True)
        count[:] = counts
        count.long_name = ("Number of contributing 50 m source-grid centres inside LINZ polygon"
                           if taupo else "Number of contributing 8 m lake-source cell centres")
        cell_method = ds.createVariable("grid_method", "u1", ("y", "x"), zlib=True)
        cell_method[:] = method
        cell_method.long_name = "Grid cell derivation"
        cell_method.flag_values = np.array([0, 1, 2], dtype=np.uint8)
        cell_method.flag_meanings = "no_data mean_of_source_centres nearest_source_cell_footprint"
        ds.Conventions = "CF-1.10"
        ds.title = f"{attrs['name']} 200 by 200 lake ground-elevation grid"
        if taupo:
            ds.source = "https://doi.org/10.5281/zenodo.6867585; LINZ NZ Lake Polygons Topo 1:50k"
            ds.license = "Zenodo record CC BY 4.0; LINZ polygons CC BY 4.0; check underlying third-party rights"
            ds.comment = ("Means of 50 m model-grid centres within the LINZ lake polygon. "
                          "The combined land/bathymetry model has no lake-bed source mask; "
                          "some polygon centres may be land or above water. Moturiki 1953 datum; "
                          "no datum conversion and no water-level subtraction. Missing cells are not zero.")
        else:
            ds.source = "https://doi.org/10.5281/zenodo.16734446; LINZ NZ Lake Polygons Topo 1:50k"
            ds.license = "DEM CC BY-SA 4.0; LINZ polygons CC BY 4.0"
            ds.comment = ("Means of source lake-classified 8 m cell centres. When output cells are finer "
                          "than 8 m, otherwise empty cells whose centres lie within a source 8 m pixel "
                          "footprint use that pixel's elevation; no coverage is extrapolated. Missing "
                          "cells are unknown/outside coverage, not zero. Elevation is not water depth.")
        ds.source_cell_total = int(expected_count)
        ds.linz_objectid = int(attrs["OBJECTID"])
        ds.grid_bounds_nztm = np.asarray(bounds)


def preview(path, grid, bounds, name, taupo=False):
    xmin, ymin, xmax, ymax = bounds
    fig, ax = plt.subplots(figsize=(9, 8), layout="constrained")
    ax.set_facecolor("#e8e8e8")
    plot = ax.imshow(grid, extent=(xmin, xmax, ymin, ymax), origin="upper", cmap=COLORMAP,
                     interpolation="nearest")
    ax.set_title(f"{name} — 200 × 200 model elevation")
    ax.set_ylabel("Northing (NZTM2000, m)")
    datum = "Moturiki 1953" if taupo else "NZVD2016"
    fig.colorbar(plot, ax=ax, label=f"Ground elevation (m, {datum}; not water depth)")
    caption = ("Grey: no data. Hayward model; LINZ outline; may include land." if taupo else
               "Grey: outside coverage / no data. Source: Pearson et al. 8 m DEM; LINZ outlines.")
    ax.set_xlabel(f"Easting (NZTM2000, m)\n{caption}", fontsize=9)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def map_overlay(path, grid, bounds):
    left, bottom, right, top = TO_WEB.transform_bounds(*bounds, densify_pts=21)
    width = height = 800
    xx = left + (np.arange(width) + 0.5) * (right - left) / width
    yy = top - (np.arange(height) + 0.5) * (top - bottom) / height
    mx, my = np.meshgrid(xx, yy)
    east, north = FROM_WEB.transform(mx, my)
    xmin, ymin, xmax, ymax = bounds
    cols = np.floor((east - xmin) * N / (xmax - xmin)).astype(np.int64)
    rows = np.floor((ymax - north) * N / (ymax - ymin)).astype(np.int64)
    valid = (cols >= 0) & (cols < N) & (rows >= 0) & (rows < N)
    sampled = np.full((height, width), np.nan)
    sampled[valid] = grid[rows[valid], cols[valid]]
    low, high = float(np.nanmin(grid)), float(np.nanmax(grid))
    normalized = np.where(np.isfinite(sampled), 0.0, np.nan) if low == high else (sampled - low) / (high - low)
    rgba = COLORMAP(np.ma.masked_invalid(normalized), bytes=True)
    Image.fromarray(rgba).save(path)
    west, south = WEB_TO_LONLAT.transform(left, bottom)
    east, north = WEB_TO_LONLAT.transform(right, top)
    return [[south, west], [north, east]], low, high


def geographic_rings(rings):
    result = []
    for ring in rings:
        arr = np.asarray(ring)
        lon, lat = TO_LONLAT.transform(arr[:, 0], arr[:, 1])
        result.append(np.column_stack((lat, lon)).tolist())
    return result


def add_taupo(record, rings, out):
    source = DATA / "taupo_hayward_2022" / "smallDEM.xyz"
    with source.open("rb") as file:
        digest = hashlib.file_digest(file, "sha256").hexdigest()
    if digest != "51604de3c8f1a290f611f0ee8b76ab007f534cfe9745cda5c95b0b80567f8490":
        raise ValueError(f"Taupo source checksum mismatch: {source}")
    xyz = np.loadtxt(source)
    if xyz.shape != (2178967, 3) or not np.isfinite(xyz).all():
        raise ValueError("Taupo model has an unexpected shape or non-finite values")
    inside = np.zeros(len(xyz), dtype=bool)
    for ring in rings:
        inside ^= PolygonPath(np.asarray(ring)).contains_points(xyz[:, :2])
    xyz = xyz[inside]
    if len(xyz) != 245370:
        raise ValueError(f"Unexpected Taupo shoreline match count: {len(xyz)}")
    bounds = lake_bounds(rings)
    sums, counts = np.zeros(N * N), np.zeros(N * N, dtype=np.int64)
    accumulate(xyz, bounds, sums, counts)
    grid = np.full(N * N, np.nan)
    np.divide(sums, counts, out=grid, where=counts > 0)
    method = (counts > 0).astype(np.uint8)
    grid, counts, method = grid.reshape(N, N), counts.reshape(N, N), method.reshape(N, N)
    stem = "Lake_Taupo__linz_60683"
    paths = [out / f"{stem}{suffix}" for suffix in (".nc", ".csv", ".png", "_overlay.png")]
    if any(path.exists() for path in paths):
        raise FileExistsError("Refusing to overwrite existing Taupo outputs")
    attrs = {"name": record["name"], "OBJECTID": 60683}
    write_netcdf(paths[0], grid, counts, method, bounds, attrs, len(xyz), taupo=True)
    np.savetxt(paths[1], grid, delimiter=",", fmt="%.9g")
    preview(paths[2], grid, bounds, attrs["name"], taupo=True)
    overlay_bounds, low, high = map_overlay(paths[3], grid, bounds)
    record.update({"status": "Available", "grid": paths[0].name, "csv": paths[1].name,
                   "preview": paths[2].name, "overlay": paths[3].name,
                   "overlay_bounds": overlay_bounds, "min_elevation": low, "max_elevation": high,
                   "source_cells": len(xyz), "occupied_grid_cells": int(np.count_nonzero(method)),
                   "nearest_footprint_cells": 0, "bounds_nztm": bounds,
                   "vertical_datum": "Moturiki 1953", "source_label": "Hayward 50 m model",
                   "source_url": "https://doi.org/10.5281/zenodo.6867585",
                   "caveat": "Combined land and bathymetry model; polygon-clipped, may include land. "
                             "Not original soundings; no datum conversion or water-level adjustment."})


def write_map(out, records):
    map_data = json.dumps(records, ensure_ascii=False).replace("</", "<\\/")
    template = (ROOT / "lake_map_template.html").read_text(encoding="utf-8")
    (out / "index.html").write_text(template.replace("__MAP_DATA__", map_data), encoding="utf-8")


def update_existing_map():
    with (OUT / "inventory.json").open(encoding="utf-8") as file:
        inventory = json.load(file)
    with (DATA / "all_lake_outlines.json").open(encoding="utf-8") as file:
        features = json.load(file)["features"]
    record = next(item for item in inventory["lakes"] if item["objectid"] == 60683)
    if record.get("overlay"):
        raise FileExistsError("Taupo already has a map overlay; refusing to overwrite it")
    rings = next(f["geometry"]["rings"] for f in features if f["attributes"]["OBJECTID"] == 60683)
    add_taupo(record, rings, OUT)
    for item in inventory["lakes"]:
        if item.get("overlay") and item["objectid"] != 60683:
            item["vertical_datum"] = "NZVD2016"
            item["source_label"] = "Pearson 8 m lake-classified DEM"
            item["source_url"] = "https://doi.org/10.5281/zenodo.16734446"
    with (OUT / "inventory.json").open("w", encoding="utf-8") as file:
        json.dump(inventory, file, ensure_ascii=False, indent=2)
    write_map(OUT, inventory["lakes"])
    print("Added Taupo to existing grid inventory and map.", flush=True)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    for filename in ("leaflet.js", "leaflet.css", "LICENSE"):
        if not (LEAFLET / filename).is_file():
            raise FileNotFoundError(f"Missing local Leaflet dependency: {LEAFLET / filename}")
    with (DATA / "largest_30_lakes.json").open(encoding="utf-8") as file:
        ranking = json.load(file)
    with (DATA / "all_lake_outlines.json").open(encoding="utf-8") as file:
        outlines = json.load(file)["features"]
    with (DATA / "geofabrics" / "cell_assignments" / "summary.json").open(encoding="utf-8") as file:
        summary = json.load(file)
    with (DATA / "lakes" / "manifest.json").open(encoding="utf-8") as file:
        manifest = json.load(file)
    OUT.mkdir(exist_ok=True)
    if any(OUT.iterdir()):
        raise FileExistsError(f"Refusing to overwrite existing output: {OUT}")
    top_ranks = {feature["attributes"]["OBJECTID"]: rank
                 for rank, feature in enumerate(ranking["features"], 1)}
    outlines.sort(key=lambda feature: (-feature["attributes"]["Shape__Area"],
                                       feature["attributes"]["OBJECTID"]))
    records = []
    for index, feature in enumerate(outlines, 1):
        attrs = feature["attributes"]
        feature_id = attrs["OBJECTID"]
        attrs["name"] = attrs["name"] or f"Unnamed lake (LINZ {feature_id})"
        rings = feature["geometry"]["rings"]
        record = {"top_30_rank": top_ranks.get(feature_id), "name": attrs["name"], "objectid": feature_id,
                  "area_km2": attrs["Shape__Area"] / 1e6,
                  "outline": geographic_rings(rings), "status": "No lake-classified cells in this DEM"}
        if feature_id == 60683:
            add_taupo(record, rings, OUT)
        elif str(feature_id) in summary["counts"]:
            filename = output_name(feature_id, summary["features"])
            source = DATA / "lakes" / filename
            expected = summary["counts"][str(feature_id)]
            if filename not in manifest["outputs"] or manifest["outputs"][filename]["cells"] != expected:
                raise ValueError(f"Incomplete source manifest for {filename}")
            bounds = lake_bounds(rings)
            grid, counts, method = grid_csv(source, expected, bounds)
            stem = filename.removesuffix(".csv.gz")
            write_netcdf(OUT / f"{stem}.nc", grid, counts, method, bounds, attrs, expected)
            np.savetxt(OUT / f"{stem}.csv", grid, delimiter=",", fmt="%.9g")
            preview(OUT / f"{stem}.png", grid, bounds, attrs["name"])
            overlay_bounds, low, high = map_overlay(OUT / f"{stem}_overlay.png", grid, bounds)
            record.update({"status": "Available", "grid": f"{stem}.nc", "csv": f"{stem}.csv",
                           "preview": f"{stem}.png", "overlay": f"{stem}_overlay.png",
                           "overlay_bounds": overlay_bounds, "min_elevation": low,
                           "max_elevation": high, "source_cells": int(expected),
                           "occupied_grid_cells": int(np.count_nonzero(method)),
                           "nearest_footprint_cells": int(np.count_nonzero(method == 2)),
                           "bounds_nztm": bounds, "vertical_datum": "NZVD2016",
                           "source_label": "Pearson 8 m lake-classified DEM",
                           "source_url": "https://doi.org/10.5281/zenodo.16734446"})
        records.append(record)
        print(f"{index}/{len(outlines)} {attrs['name']}: {record['status']}", flush=True)
    with (OUT / "inventory.json").open("x", encoding="utf-8") as file:
        json.dump({"ranking": ranking["ranking"], "lakes": records}, file, ensure_ascii=False, indent=2)
    shutil.copytree(LEAFLET, OUT / "vendor" / "leaflet")
    write_map(OUT, records)
    print("Completed grid inventory and map.", flush=True)


if __name__ == "__main__":
    if sys.argv[1:] == ["--add-taupo"]:
        update_existing_map()
    elif not sys.argv[1:]:
        main()
    else:
        raise SystemExit("Usage: python make_lake_grids.py [--add-taupo]")
