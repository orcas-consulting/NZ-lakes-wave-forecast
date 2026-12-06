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
from add_wave_period import digest_source

SPEEDS = (5, 10, 15, 20, 25, 30)
DIRECTIONS = range(0, 360, 30)


def block(path, *, allow_negative=False):
    a = np.fromstring(path.read_text(encoding="ascii"), sep=" ")
    if (a.size != 40000 or not np.isfinite(a).all()
            or (not allow_negative and np.any((a < 0) & (a != -9)))):
        raise ValueError(f"Invalid SWAN output grid: {path}")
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
    overlay = folder / "hs_overlay_palette4.png"
    with Image.open(overlay) as image:
        image.verify()
    z.write(overlay, prefix + overlay.name)
    preview = folder / "hs_preview_palette4.png"
    with Image.open(preview) as image:
        rgba = image.convert("RGBA")
        if rgba.getchannel("A").getextrema() != (255, 255):
            raise ValueError(f"Unexpected transparent preview: {preview}")
        compressed = io.BytesIO()
        rgba.convert("RGB").quantize(colors=256, method=Image.Quantize.MEDIANCUT,
                                      dither=Image.Dither.NONE).save(compressed, format="PNG")
    z.writestr(prefix + preview.name, compressed.getvalue())


def checked_period(period_root, folder, lake):
    period_folder = period_root / str(lake["objectid"]) / folder.name
    status = json.loads((period_folder / "status.json").read_text(encoding="utf-8"))
    case = json.loads((period_folder / "case.json").read_text(encoding="utf-8"))
    if status.get("status") != "validated" or status.get("period_quantity") != "TPS":
        raise ValueError(f"Unusable TPS case: {period_folder}")
    if (status.get("source_sha256") != digest_source(folder)
            or case["lake"]["grid_sha256"] != lake["grid_sha256"]
            or case["lake"]["reference_level"] != lake["reference_level"]):
        raise ValueError(f"TPS inputs do not match original Hs case: {period_folder}")
    if hashlib.sha256((period_folder / "tp.txt").read_bytes()).hexdigest() != status.get("tp_sha256"):
        raise ValueError(f"TPS checksum differs: {period_folder}")
    hs = block(folder / "hs.txt")
    if not np.array_equal(hs, block(period_folder / "hs.txt")):
        raise ValueError(f"TPS rerun changed Hs: {period_folder}")
    if not np.array_equal(block(folder / "depth.txt", allow_negative=True),
                          block(period_folder / "depth.txt", allow_negative=True)):
        raise ValueError(f"TPS rerun changed depths: {period_folder}")
    tp = block(period_folder / "tp.txt")
    if np.any((hs > 0) & (tp == 0)):
        raise ValueError(f"Invalid zero TPS on nonzero wave cells: {period_folder}")
    unavailable = int(((hs > 0) & (tp == -9)).sum())
    if unavailable != status.get("unavailable_tp_cells", 0):
        raise ValueError(f"TPS exception-cell count differs from status: {period_folder}")
    return np.where((hs > 0) & (tp > 0), tp, np.nan).astype(np.float32)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, required=True, help="Original workspace containing data/")
    parser.add_argument("--output", type=Path, required=True, help="New directory for release ZIP files")
    parser.add_argument("--version", required=True, help="Immutable data release version")
    parser.add_argument("--period-data", type=Path, help="Completed, validated SWAN TPS rerun directory")
    args = parser.parse_args()
    root = args.workspace.resolve()
    models = root / "data" / "swan_models"
    grids = root / "data" / "lake_grids_refined"
    lakes = json.loads((models / "inventory.json").read_text(encoding="utf-8"))
    period_summary = None
    if args.period_data is not None:
        period_summary = json.loads((args.period_data / "summary.json").read_text(encoding="utf-8"))
        count = len(lakes) * len(SPEEDS) * len(DIRECTIONS)
        if (period_summary.get("period_quantity") != "TPS"
                or period_summary.get("expected_cases") != count
                or period_summary.get("selected_cases") != count
                or period_summary.get("validated_cases") != count
                or period_summary.get("failed_cases") != 0):
            raise ValueError("TPS batch is incomplete or has failures; no period release can be packaged")
    args.output.mkdir(parents=True, exist_ok=False)
    manifest = {"schema_version": 1, "data_version": args.version, "lakes": [],
                "wave_display": {"minimum_m": 0, "maximum_m": 3, "power_gamma": 0.5,
                                 "overlay_image": "hs_overlay_palette4.png",
                                 "preview_image": "hs_preview_palette4.png",
                                 "above_maximum": "top colour; numeric Hs is not clipped"}}
    if period_summary is not None:
        manifest["wave_period"] = {
            "swan_quantity": "TPS", "units": "s",
            "definition": "Smoothed relative spectral peak period; no currents are modelled",
            "zero_waves": "undefined (NaN)",
            "missing_values": "SWAN -9 exceptions remain NaN, including on some positive-Hs cells",
            "provenance": "period_provenance.json",
        }
    with zipfile.ZipFile(args.output / "lookup.zip", "x", compression=zipfile.ZIP_STORED) as lookup, \
         zipfile.ZipFile(args.output / "site-data.zip", "x", compression=zipfile.ZIP_STORED) as site:
        site.write(models / "inventory.json", "data/swan_models/inventory.json")
        site.write(grids / "inventory.json", "data/lake_grids_refined/inventory.json")
        if period_summary is not None:
            site.writestr("data/period_provenance.json",
                          json.dumps(period_summary, ensure_ascii=False, indent=2) + "\n")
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
            tp_cube = np.empty_like(cube) if args.period_data is not None else None
            for si, speed in enumerate(SPEEDS):
                for di, direction in enumerate(DIRECTIONS):
                    slug = f"u{speed:02d}_d{direction:03d}"
                    folder = models / str(lake["objectid"]) / slug
                    cube[si, di] = checked(folder, lake)
                    if tp_cube is not None:
                        tp_cube[si, di] = checked_period(args.period_data, folder, lake)
                    add_case(site, folder, lake["objectid"], slug)
            folder = models / str(lake["objectid"]) / "calm_analytic"
            calm = checked(folder, lake, calm=True)
            add_case(site, folder, lake["objectid"], "calm_analytic")
            data = io.BytesIO()
            arrays = {"hs": cube, "calm": calm, "x": x, "y": y}
            if tp_cube is not None:
                arrays["tp"] = tp_cube
            np.savez_compressed(data, **arrays)
            payload = data.getvalue()
            with np.load(io.BytesIO(payload), allow_pickle=False) as packed:
                for name, values in arrays.items():
                    if not np.array_equal(packed[name], values, equal_nan=True):
                        raise ValueError(f"Lookup round trip failed for {lake['name']}/{name}")
            lookup.writestr(f"data/lookup/{lake['objectid']}.npz", payload)
            info = {**lake, "lookup_sha256": hashlib.sha256(payload).hexdigest(),
                    "lookup_bytes": len(payload)}
            if tp_cube is not None:
                info["period_quantity"] = "TPS"
            manifest["lakes"].append(info)
            print(f"Packaged {lake['objectid']}: 72 cases and calm", flush=True)
        site.writestr("data/manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    for path in (args.output / "lookup.zip", args.output / "site-data.zip"):
        print(f"{path}: {path.stat().st_size} bytes, sha256 {hashlib.sha256(path.read_bytes()).hexdigest()}", flush=True)


if __name__ == "__main__":
    main()
