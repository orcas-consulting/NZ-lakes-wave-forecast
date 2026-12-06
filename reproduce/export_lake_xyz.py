"""Export lake-classified 8 m DEM cells as per-LINZ-feature XYZ files."""

import gzip
import io
import json
import re
import tarfile
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "geofabrics"
OUTPUT = ROOT / "data" / "lakes"
TILES = DATA / "lake_dem_tiles"
URL = "https://zenodo.org/api/records/16734446/files/hydrologically_conditioned_DEM.tar/content"
ARCHIVE_SIZE = 25533071360


def retrieve_tile(member):
    target = TILES / member["name"]
    if target.exists():
        if target.stat().st_size != member["size"]:
            raise ValueError(f"Existing tile has the wrong size: {target}")
        return target.read_bytes()
    start = member["offset"]
    end = start + member["size"] - 1
    header_start = start - 512
    header_request = urllib.request.Request(URL, headers={"Range": f"bytes={header_start}-{start - 1}"})
    with urllib.request.urlopen(header_request, timeout=60) as response:
        expected_header = f"bytes {header_start}-{start - 1}/{ARCHIVE_SIZE}"
        if response.status != 206 or response.headers.get("Content-Range") != expected_header:
            raise ValueError(f"Unexpected tar-header response for {member['name']}")
        header = response.read()
    if len(header) != 512:
        raise ValueError(f"Incomplete tar header for {member['name']}")
    info = tarfile.TarInfo.frombuf(header, "utf-8", "surrogateescape")
    if info.name != member["name"] or info.size != member["size"]:
        raise ValueError(f"Archive index does not match tar header for {member['name']}")
    request = urllib.request.Request(URL, headers={"Range": f"bytes={start}-{end}"})
    with urllib.request.urlopen(request, timeout=180) as response:
        expected = f"bytes {start}-{end}/{ARCHIVE_SIZE}"
        if response.status != 206 or response.headers.get("Content-Range") != expected:
            raise ValueError(f"Unexpected HTTP response for {member['name']}: {response.status}, {response.headers}")
        data = response.read()
    if len(data) != member["size"]:
        raise ValueError(f"Incomplete download of {member['name']}: {len(data)} bytes")
    with target.open("xb") as file:
        file.write(data)
    return data


def output_name(feature_id, features):
    if feature_id == -1:
        return "unmatched.csv.gz"
    if feature_id == -2:
        return "overlapping_polygons.csv.gz"
    attrs = features[str(feature_id)]
    label = attrs.get("name") or f"unnamed_lake_{feature_id}"
    ascii_label = unicodedata.normalize("NFKD", label).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", ascii_label).strip("_") or "lake"
    return f"{slug}__linz_{feature_id}.csv.gz"


def validate_grids(source, dem):
    if source.size != dem.size or dem.size != (3750, 3750):
        raise ValueError("Source and DEM grid sizes do not match")
    for tag in (33550, 33922, 34735, 34737):
        if source.tag_v2.get(tag) != dem.tag_v2.get(tag):
            raise ValueError(f"Source and DEM georeferencing differs at GeoTIFF tag {tag}")
    geokeys = dem.tag_v2[34735]
    if (3072, 0, 1, 2193) not in [tuple(geokeys[i:i + 4]) for i in range(4, len(geokeys), 4)]:
        raise ValueError("DEM does not declare EPSG:2193")
    metadata = ET.fromstring(dem.tag_v2[42112])
    values = {item.attrib.get("name"): item.text for item in metadata.findall("Item")}
    if values.get("units") != "m" or values.get("vertical_datum") != "EPSG:7839":
        raise ValueError(f"Unexpected DEM vertical metadata: {values}")


def main():
    with (DATA / "lake_dem_members.json").open(encoding="utf-8") as file:
        members = {member["name"]: member for member in json.load(file)}
    with (DATA / "lake_tiles.json").open(encoding="utf-8") as file:
        tiles = json.load(file)
    with (DATA / "cell_assignments" / "summary.json").open(encoding="utf-8") as file:
        summary = json.load(file)
    if set(members) != {tile["file"] for tile in tiles}:
        raise ValueError("DEM archive index does not match the lake tile list")
    OUTPUT.mkdir(exist_ok=True)
    if any(OUTPUT.iterdir()):
        raise FileExistsError(f"Refusing to overwrite existing files in {OUTPUT}")
    TILES.mkdir(exist_ok=True)
    outputs = {}
    with tarfile.open(DATA / "data_source.tar") as archive:
        for i, tile in enumerate(tiles, 1):
            name = tile["file"]
            tile_bytes = retrieve_tile(members[name])
            with archive.extractfile(name) as stream:
                source_bytes = stream.read()
            with Image.open(io.BytesIO(source_bytes)) as source, Image.open(io.BytesIO(tile_bytes)) as dem:
                validate_grids(source, dem)
                source_values = np.asarray(source).ravel()
                elevations = np.asarray(dem).ravel()
                scale = dem.tag_v2[33550]
                tie = dem.tag_v2[33922]
                if source_values.size != 3750 * 3750 or elevations.size != source_values.size:
                    raise ValueError(f"Could not decode raster pixels: {name}")
                with np.load(DATA / "cell_assignments" / (Path(name).stem + ".npz")) as mapping:
                    flat = mapping["flat_indices"]
                    ids = mapping["feature_ids"]
                if len(flat) != tile["count"] or not np.all(source_values[flat] == 9):
                    raise ValueError(f"Source mask mismatch: {name}")
                if not np.all(np.isfinite(elevations[flat])):
                    raise ValueError(f"Missing DEM elevations in lake cells: {name}")
                for feature_id in np.unique(ids):
                    chosen = flat[ids == feature_id]
                    rows, cols = np.divmod(chosen, 3750)
                    xyz = np.column_stack((tie[3] + (cols + 0.5) * scale[0],
                                           tie[4] - (rows + 0.5) * scale[1],
                                           elevations[chosen]))
                    filename = output_name(int(feature_id), summary["features"])
                    path = OUTPUT / filename
                    is_new = not path.exists()
                    with gzip.open(path, "at", encoding="ascii", newline="") as file:
                        if is_new:
                            file.write("easting_m,northing_m,ground_elevation_m\n")
                        np.savetxt(file, xyz, delimiter=",", fmt=("%.3f", "%.3f", "%.9g"))
                    entry = outputs.setdefault(filename, {"feature_id": int(feature_id), "cells": 0, "source_tiles": []})
                    entry["cells"] += len(chosen)
                    entry["source_tiles"].append(name)
            print(f"{i}/{len(tiles)} {name}", flush=True)
    for entry in outputs.values():
        if entry["cells"] != summary["counts"][str(entry["feature_id"])]:
            raise ValueError(f"Export count mismatch: {entry}")
    manifest = {
        "product": "8 m processed DEM lake-source cell centres, not original soundings or water depth",
        "dem_source": "https://doi.org/10.5281/zenodo.16734446",
        "dem_licence": "CC BY-SA 4.0",
        "polygon_source": "https://services.arcgis.com/xdsHIIxuCWByZiCB/arcgis/rest/services/NZ_Lake_Polygons_Topo_1_50k/FeatureServer/0",
        "polygon_licence": "CC BY 4.0",
        "horizontal_crs": "EPSG:2193",
        "vertical_datum": "EPSG:7839 (NZVD2016 height), metres",
        "caveats": summary["boundary_caveat"],
        "features": summary["features"],
        "outputs": outputs,
    }
    with (OUTPUT / "manifest.json").open("x", encoding="utf-8") as file:
        json.dump(manifest, file, ensure_ascii=False, indent=2)
    print(f"Completed {len(outputs)} output files.", flush=True)


if __name__ == "__main__":
    main()
