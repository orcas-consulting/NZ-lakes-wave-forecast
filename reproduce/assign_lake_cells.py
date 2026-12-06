"""Associate GeoFabrics lake-source cells with LINZ shoreline polygons."""

import io
import json
import tarfile
from collections import Counter
from pathlib import Path

import numpy as np
from matplotlib.path import Path as PolygonPath
from PIL import Image


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "geofabrics"
OUTPUT = DATA / "cell_assignments"


def load_polygons():
    with (DATA / "linz_lake_candidates.json").open(encoding="utf-8") as file:
        collection = json.load(file)
    if collection["crs"] != "EPSG:2193":
        raise ValueError("Unexpected LINZ polygon CRS")
    polygons = []
    for feature in collection["features"]:
        rings = [np.asarray(ring, dtype=np.float64) for ring in feature["geometry"]["rings"]]
        if not rings:
            raise ValueError(f"Polygon has no rings: {feature['attributes']}")
        vertices = np.concatenate(rings)
        polygons.append(
            (
                feature["attributes"],
                (vertices[:, 0].min(), vertices[:, 1].min(), vertices[:, 0].max(), vertices[:, 1].max()),
                [PolygonPath(ring) for ring in rings],
            )
        )
    return polygons


def assign_tile(image, polygons):
    if image.size != (3750, 3750):
        raise ValueError(f"Unexpected image size: {image.size}")
    scale = image.tag_v2[33550]
    tie = image.tag_v2[33922]
    if tuple(scale[:2]) != (8.0, 8.0) or tuple(tie[:3]) != (0.0, 0.0, 0.0):
        raise ValueError(f"Unexpected raster georeferencing: {scale}, {tie}")
    source = np.asarray(image)
    if source.shape != (image.height, image.width):
        raise ValueError(f"Could not decode raster pixels: {source.shape}")
    flat = np.flatnonzero(source.ravel() == 9).astype(np.int32)
    rows, cols = np.divmod(flat, image.width)
    x = tie[3] + (cols + 0.5) * scale[0]
    y = tie[4] - (rows + 0.5) * scale[1]
    # -1 is outside all candidate polygons; -2 intersects multiple polygons.
    assigned = np.full(flat.size, -1, dtype=np.int32)
    for attrs, (xmin, ymin, xmax, ymax), rings in polygons:
        in_bounds = np.flatnonzero((x >= xmin) & (x <= xmax) & (y >= ymin) & (y <= ymax))
        if not in_bounds.size:
            continue
        points = np.column_stack((x[in_bounds], y[in_bounds]))
        inside = np.zeros(in_bounds.size, dtype=bool)
        for ring in rings:
            inside ^= ring.contains_points(points)
        hits = in_bounds[inside]
        existing = assigned[hits]
        assigned[hits] = np.where(existing == -1, attrs["OBJECTID"], -2)
    return flat, assigned


def main():
    polygons = load_polygons()
    with (DATA / "lake_tiles.json").open(encoding="utf-8") as file:
        tiles = json.load(file)
    OUTPUT.mkdir(exist_ok=True)
    if any(OUTPUT.iterdir()):
        raise FileExistsError(f"Refusing to overwrite existing assignments in {OUTPUT}")
    counts = Counter()
    with tarfile.open(DATA / "data_source.tar") as archive:
        for index, tile in enumerate(tiles, 1):
            name = tile["file"]
            member = archive.getmember(name)
            stream = archive.extractfile(member)
            if stream is None:
                raise ValueError(f"Not a regular file: {name}")
            with stream:
                data = stream.read()
            with Image.open(io.BytesIO(data)) as image:
                flat, assigned = assign_tile(image, polygons)
            if flat.size != tile["count"]:
                raise ValueError(f"Source-cell count mismatch in {name}")
            np.savez_compressed(OUTPUT / (Path(name).stem + ".npz"), flat_indices=flat, feature_ids=assigned)
            unique, numbers = np.unique(assigned, return_counts=True)
            counts.update({int(key): int(value) for key, value in zip(unique, numbers)})
            print(f"{index}/{len(tiles)} {name}: {flat.size} cells", flush=True)
    summary = {
        "description": "Code 9 source cells associated with LINZ polygons by cell centre; -1 unmatched, -2 overlapping.",
        "boundary_caveat": "Points on polygon boundaries have undefined inclusion; shorelines and survey dates may differ.",
        "counts": dict(counts),
        "features": {str(attrs["OBJECTID"]): attrs for attrs, _, _ in polygons},
    }
    with (OUTPUT / "summary.json").open("x", encoding="utf-8") as file:
        json.dump(summary, file, ensure_ascii=False, indent=2)
    print("counts:", dict(counts), flush=True)


if __name__ == "__main__":
    main()
