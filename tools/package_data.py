"""Package verified existing SWAN results, without modifying original data."""

import argparse
import hashlib
import io
import json
from pathlib import Path
import zipfile

import netCDF4
import numpy as np
from PIL import Image

SPEEDS = (5, 10, 15, 20, 25, 30)
DIRECTIONS = range(0, 360, 30)


def block(path):
    a = np.fromstring(path.read_text(encoding="ascii"), sep=" ")
    if a.size != 40000 or not np.isfinite(a).all() or np.any((a < 0) & (a != -9)):
        raise ValueError(f"Invalid SWAN wave grid: {path}")
    return a.reshape(200, 200)


def checked(folder, lake, calm=False):
    status = json.loads((folder / "status.json").read_text(encoding="utf-8"))
    case = json.loads((folder / "case.json").read_text(encoding="utf-8"))
    if status["status"] != ("analytic_calm" if calm else "validated"):
        raise ValueError(f"Unusable case: {folder}")
    if case["lake"]["grid_sha256"] != lake["grid_sha256"] or case["lake"]["reference_level"] != lake["reference_level"]:
        raise ValueError(f"Case inputs do not match inventory: {folder}")
    a = block(folder / "hs.txt")
    wet = a >= 0
    if not wet.any() or wet.sum() != status["wet_output_cells"] or not np.isclose(
        a[wet].max(), status["maximum_hs_m"], rtol=0, atol=1e-8
    ):
        raise ValueError(f"Case values do not match status: {folder}")
    if calm and np.any(a[wet] != 0):
        raise ValueError(f"Invalid calm case: {folder}")
    return np.where(wet, a, np.nan).astype(np.float32)


def add_case(z, folder, objectid, slug):
    prefix = f"data/swan_models/{objectid}/{slug}/"
    z.write(folder / "status.json", prefix + "status.json")
    overlay = folder / "hs_overlay_palette3.png"
    with Image.open(overlay) as image:
        image.verify()
    z.write(overlay, prefix + overlay.name)
    preview = folder / "hs_preview_palette3.png"
    with Image.open(preview) as image:
        rgba = image.convert("RGBA")
        if rgba.getchannel("A").getextrema() != (255, 255):
            raise ValueError(f"Unexpected transparent preview: {preview}")
        compressed = io.BytesIO()
        rgba.convert("RGB").quantize(colors=256, method=Image.Quantize.MEDIANCUT,
                                      dither=Image.Dither.NONE).save(compressed, format="PNG")
    z.writestr(prefix + preview.name, compressed.getvalue())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, required=True, help="Original workspace containing data/")
    parser.add_argument("--output", type=Path, required=True, help="New directory for release ZIP files")
    parser.add_argument("--version", required=True, help="Immutable data release version")
    args = parser.parse_args()
    root = args.workspace.resolve()
    models = root / "data" / "swan_models"
    grids = root / "data" / "lake_grids_refined"
    lakes = json.loads((models / "inventory.json").read_text(encoding="utf-8"))
    args.output.mkdir(parents=True, exist_ok=False)
    manifest = {"schema_version": 1, "data_version": args.version, "lakes": []}
    with zipfile.ZipFile(args.output / "lookup.zip", "x", compression=zipfile.ZIP_STORED) as lookup, \
         zipfile.ZipFile(args.output / "site-data.zip", "x", compression=zipfile.ZIP_STORED) as site:
        site.write(models / "inventory.json", "data/swan_models/inventory.json")
        site.write(grids / "inventory.json", "data/lake_grids_refined/inventory.json")
        for lake in lakes:
            grid = grids / lake["grid"]
            if hashlib.sha256(grid.read_bytes()).hexdigest() != lake["grid_sha256"]:
                raise ValueError(f"Grid checksum mismatch: {grid}")
            with netCDF4.Dataset(str(grid)) as ds:
                x = np.asarray(ds.variables["x"][:], dtype=np.float64)
                y = np.asarray(ds.variables["y"][:], dtype=np.float64)
                crs = {k: ds.variables["crs"].getncattr(k) for k in ds.variables["crs"].ncattrs()}
                crs = {k: v.item() if isinstance(v, np.generic) else v for k, v in crs.items()}
            if manifest.get("crs") and manifest["crs"] != crs:
                raise ValueError(f"Grid CRS differs: {grid}")
            manifest["crs"] = crs
            cube = np.empty((6, 12, 200, 200), dtype=np.float32)
            for si, speed in enumerate(SPEEDS):
                for di, direction in enumerate(DIRECTIONS):
                    slug = f"u{speed:02d}_d{direction:03d}"
                    folder = models / str(lake["objectid"]) / slug
                    cube[si, di] = checked(folder, lake)
                    add_case(site, folder, lake["objectid"], slug)
            folder = models / str(lake["objectid"]) / "calm_analytic"
            calm = checked(folder, lake, calm=True)
            add_case(site, folder, lake["objectid"], "calm_analytic")
            data = io.BytesIO()
            np.savez_compressed(data, hs=cube, calm=calm, x=x, y=y)
            payload = data.getvalue()
            with np.load(io.BytesIO(payload), allow_pickle=False) as packed:
                if not np.array_equal(packed["hs"], cube, equal_nan=True):
                    raise ValueError(f"Lookup round trip failed for {lake['name']}")
            lookup.writestr(f"data/lookup/{lake['objectid']}.npz", payload)
            manifest["lakes"].append({**lake, "lookup_sha256": hashlib.sha256(payload).hexdigest(),
                                      "lookup_bytes": len(payload)})
            print(f"Packaged {lake['objectid']}: 72 cases and calm", flush=True)
        site.writestr("data/manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    for path in (args.output / "lookup.zip", args.output / "site-data.zip"):
        print(f"{path}: {path.stat().st_size} bytes, sha256 {hashlib.sha256(path.read_bytes()).hexdigest()}", flush=True)


if __name__ == "__main__":
    main()
