"""Prepare and run provisional stationary SWAN lake cases."""

import argparse
from functools import lru_cache
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, PowerNorm
import netCDF4
import numpy as np
from PIL import Image
from pyproj import Transformer

ROOT = Path(__file__).resolve().parent
GRIDS = ROOT / "data" / "lake_grids_refined"
MODELS = ROOT / "data" / "swan_models"
SPEEDS = (0, 5, 10, 15, 20, 25, 30)
DIRECTIONS = tuple(range(0, 360, 30))
MISSING = -9999
PALETTE = json.loads((ROOT / "swan_palette.json").read_text(encoding="utf-8"))
WAVE_COLORMAP = LinearSegmentedColormap.from_list("lake_waves", PALETTE).copy()
WAVE_COLORMAP.set_bad((0, 0, 0, 0))
WAVE_NORM = PowerNorm(gamma=0.5, vmin=0, vmax=3, clip=True)
OVERLAY_IMAGE = "hs_overlay_palette4.png"
PREVIEW_IMAGE = "hs_preview_palette4.png"
TO_LL = Transformer.from_crs(2193, 4326, always_xy=True)
TO_NZTM = Transformer.from_crs(4326, 2193, always_xy=True)
TO_WEB = Transformer.from_crs(2193, 3857, always_xy=True)
FROM_WEB = Transformer.from_crs(3857, 2193, always_xy=True)


def dump(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def grid_data(lake):
    with netCDF4.Dataset(str(GRIDS / lake["grid"])) as ds:
        x = np.asarray(ds.variables["x"][:], dtype=float)
        y = np.asarray(ds.variables["y"][:], dtype=float)
        z = np.ma.filled(ds.variables["ground_elevation"][:], np.nan)
    if z.shape != (200, 200) or not np.all(np.diff(x) > 0) or not np.all(np.diff(y) < 0):
        raise ValueError(f"Unexpected grid orientation or size: {lake['grid']}")
    if not np.allclose(np.diff(x), x[1] - x[0]) or not np.allclose(np.diff(y), y[1] - y[0]):
        raise ValueError(f"Nonuniform grid: {lake['grid']}")
    return x, y, z


def verified_grid_data(lake):
    x, y, z = grid_data(lake)
    if hashlib.sha256((GRIDS / lake["grid"]).read_bytes()).hexdigest() != lake["grid_sha256"]:
        raise ValueError("Input grid changed since inventory generation")
    return x, y, z


def reference_level(lake, attributes):
    if lake["objectid"] == 60683:
        return {
            "level_m": 356.9, "datum": "Moturiki 1953",
            "source": "https://doi.org/10.5194/nhess-23-955-2023",
            "qualification": "Published scenario, not a measured mean or current level.",
        }
    value = attributes.get("elevation")
    if not isinstance(value, (int, float)) or not math.isfinite(value) or value == 0:
        return None
    return {
        "level_m": value, "datum": "mean sea level, local datum unspecified",
        "source": "https://docs.topo.linz.govt.nz/data-dictionary/tdd-class-lake_poly.html",
        "qualification": "Topo map elevation, date and vertical datum unspecified; provisionally treated as NZVD2016 without a verified transformation. Not a verified mean or current level.",
    }


def prepare():
    lakes = json.loads((GRIDS / "inventory.json").read_text(encoding="utf-8"))["lakes"]
    features = json.loads((ROOT / "data" / "geofabrics" / "cell_assignments" / "summary.json").read_text(encoding="utf-8"))["features"]
    MODELS.mkdir(parents=True, exist_ok=True)
    index = []
    for lake in lakes:
        if not lake.get("grid") or lake["area_km2"] < 1:
            continue
        x, y, z = grid_data(lake)
        level = reference_level(lake, features.get(str(lake["objectid"]), {}))
        longitude, latitude = TO_LL.transform(float((x[0] + x[-1]) / 2), float((y[0] + y[-1]) / 2))
        north_x, north_y = TO_NZTM.transform(longitude, latitude + 0.0001)
        center_x, center_y = TO_NZTM.transform(longitude, latitude)
        north_angle = math.degrees(math.atan2(north_y - center_y, north_x - center_x))
        entry = {
            "objectid": lake["objectid"], "name": lake["name"], "area_km2": lake["area_km2"],
            "grid": lake["grid"], "grid_sha256": hashlib.sha256((GRIDS / lake["grid"]).read_bytes()).hexdigest(),
            "vertical_datum": lake["vertical_datum"], "reference_level": level,
            "coordinates": [longitude, latitude], "north_angle_degrees": north_angle,
            "x0_nztm": float(x[0]), "y0_nztm": float(y[-1]),
            "dx_m": float(x[1] - x[0]), "dy_m": float(y[0] - y[1]),
            "overlay_bounds": lake["overlay_bounds"], "source": lake["source_url"],
            "status": "ready_provisional" if level else "blocked_no_referenced_level",
            "finite_cells": int(np.isfinite(z).sum()),
        }
        if level:
            entry["bed_above_reference_cells"] = int(np.sum(np.isfinite(z) & (z >= level["level_m"])))
            entry["reference_minus_max_bed_m"] = float(level["level_m"] - np.nanmax(z))
            if entry["reference_minus_max_bed_m"] > 10:
                entry["status"] = "blocked_level_bed_discrepancy"
        index.append(entry)
    path = MODELS / "inventory.json"
    if path.exists():
        raise FileExistsError(f"Refusing to overwrite {path}")
    dump(path, index)
    print(f"Prepared inventory: {len(index)} lakes, {sum(x['status'] == 'ready_provisional' for x in index)} provisional levels.")


def run_case(lake, speed, direction, timeout):
    if lake["status"] != "ready_provisional":
        raise ValueError(f"Lake is blocked: {lake['status']}")
    if speed not in SPEEDS or direction not in DIRECTIONS:
        raise ValueError("Wind must use a requested speed and 30-degree direction")
    if speed == 0:
        raise ValueError("Calm is an assumed zero-wave field; use the calm command, not SWAN")
    x, y, z = verified_grid_data(lake)
    folder = MODELS / str(lake["objectid"]) / f"u{speed:02d}_d{direction:03d}"
    folder.mkdir(parents=True, exist_ok=False)
    bottom = np.where(np.isfinite(z), lake["reference_level"]["level_m"] - z, MISSING)
    np.savetxt(folder / "bottom.txt", bottom, fmt="%.5f")
    dx, dy = lake["dx_m"], lake["dy_m"]
    commands = f"""PROJECT 'lake' '0001'
SET level=0 nor={lake['north_angle_degrees']:.6f} NAUTICAL
MODE STATIONARY
COORDINATES CARTESIAN
CGRID REGULAR 0 0 0 {199*dx:.6f} {199*dy:.6f} 199 199 CIRCLE 36 0.04 2.0 30
INPGRID BOTTOM REGULAR 0 0 0 199 199 {dx:.6f} {dy:.6f} EXCEPTION {MISSING}
READINP BOTTOM 1 'bottom.txt' 1 0 FREE
WIND {speed} {direction}
GEN3 WESTH
BLOCK 'COMPGRID' NOHEADER 'hs.txt' LAYOUT 1 HSIGN
BLOCK 'COMPGRID' NOHEADER 'depth.txt' LAYOUT 1 DEPTH
BLOCK 'COMPGRID' NOHEADER 'tp.txt' LAYOUT 1 TPS
COMPUTE
STOP
"""
    (folder / "INPUT").write_text(commands, encoding="ascii")
    dump(folder / "case.json", {"lake": lake, "wind_speed_ms": speed, "wind_from_true_north_degrees": direction,
                                  "period_quantity": "TPS",
                                  "unknown_cells": "SWAN exception; may include missing water and artificially block wave propagation",
                                  "spectrum": "36 directions, 0.04-2 Hz, 30 frequency meshes; GEN3 WESTH; defaults otherwise"})
    started = time.monotonic()
    env = os.environ.copy()
    env["OMP_NUM_THREADS"] = "1"
    status = {"status": "failed", "seconds": None}
    try:
        with (folder / "stdout.txt").open("w", encoding="utf-8") as stdout:
            result = subprocess.run([str(Path(r"C:\Program Files\swan\swan.exe"))], cwd=folder, env=env,
                                    stdout=stdout, stderr=subprocess.STDOUT, timeout=timeout, check=False)
        status["returncode"] = result.returncode
        status["normal_end"] = (folder / "norm_end").exists()
        status["status"] = "needs_quality_check" if result.returncode == 0 and status["normal_end"] else "failed"
    except subprocess.TimeoutExpired:
        status["status"] = "timeout"
    finally:
        status["seconds"] = round(time.monotonic() - started, 2)
        dump(folder / "status.json", status)
    if status["status"] == "needs_quality_check":
        validate_case(folder)
    status = json.loads((folder / "status.json").read_text(encoding="utf-8"))
    print(f"{folder}: {status}", flush=True)
    return status


def create_calm(lake):
    if lake["status"] != "ready_provisional":
        raise ValueError(f"Lake is blocked: {lake['status']}")
    _, _, z = verified_grid_data(lake)
    wet = np.isfinite(z) & (z < lake["reference_level"]["level_m"])
    if not wet.any():
        raise ValueError("No known wet grid cells at the reference level")
    folder = MODELS / str(lake["objectid"]) / "calm_analytic"
    folder.mkdir(parents=True, exist_ok=False)
    hs = np.where(wet, 0.0, np.nan)
    case = {"lake": lake, "wind_speed_ms": 0, "wind_from_true_north_degrees": None,
            "method": "analytic_calm", "assumption": "Zero waves at zero wind; no residual or incoming waves.",
            "mask": "Known bed below the provisional reference level; unknown and dry cells excluded."}
    dump(folder / "case.json", case)
    np.savetxt(folder / "hs.txt", np.where(wet, 0, -9), fmt="%.1f")
    draw_images(folder, hs, case)
    dump(folder / "status.json", {"status": "analytic_calm", "wet_output_cells": int(wet.sum()),
                                  "maximum_hs_m": 0, "method": case["assumption"]})
    print(f"Assumed calm field: {folder}; {wet.sum()} known wet cells", flush=True)


def parse_block(path):
    numbers = np.fromstring(path.read_text(encoding="ascii"), sep=" ")
    if numbers.size != 40000 or not np.isfinite(numbers).all():
        raise ValueError(f"{path.name}: expected 40,000 finite values, got {numbers.size}")
    return numbers.reshape((200, 200))


def checked_outputs(folder):
    log = (folder / "PRINT").read_text(encoding="utf-8", errors="replace")
    if re.search(r"\*\*\s*(?:Severe\s+)?Error", log, re.I):
        raise ValueError("SWAN print file reports an error")
    accuracy = re.findall(r"accuracy OK in\s+([\d.]+)\s*%.*?\(\s*([\d.]+)\s*%\s*required\)", log, re.I)
    if not accuracy:
        raise ValueError("No recognizable SWAN convergence criterion in PRINT")
    achieved, required = map(float, accuracy[-1])
    if achieved < required:
        raise ValueError(f"SWAN did not converge: {achieved}% < {required}%")
    hs, depth = parse_block(folder / "hs.txt"), parse_block(folder / "depth.txt")
    bottom = np.loadtxt(folder / "bottom.txt")
    valid = hs >= 0
    if not valid.any() or np.any((hs < 0) & (hs != -9)):
        raise ValueError("Unexpected wave-height output or no wet output cells")
    if np.any(valid & ((bottom <= 0) | (depth <= 0))):
        raise ValueError("Wave output exists on an unknown or dry input cell")
    if not np.allclose(depth[valid], np.maximum(bottom[valid], 0.05), rtol=0.00051, atol=0.001):
        raise ValueError("SWAN output depths do not match input depths")
    case = json.loads((folder / "case.json").read_text(encoding="utf-8"))
    quality = {
        "convergence_summary": f"{achieved:g}% of wet points met {required:g}% criterion",
        "wet_output_cells": int(valid.sum()), "maximum_hs_m": float(hs[valid].max()),
        "removed_point_warnings": log.count("Point removed from computational grid"),
    }
    tp = None
    if case.get("period_quantity") == "TPS":
        tp = parse_block(folder / "tp.txt")
        if np.any((tp < 0) & (tp != -9)) or np.any((hs > 0) & (tp == 0)):
            raise ValueError("Invalid TPS output on cells with nonzero waves")
        quality["unavailable_tp_cells"] = int(((hs > 0) & (tp == -9)).sum())
        tp = np.where((hs > 0) & (tp > 0), tp, np.nan)
    return hs, depth, tp, quality


def validate_case(folder):
    status_path = folder / "status.json"
    status = json.loads(status_path.read_text(encoding="utf-8"))
    if status["status"] not in ("needs_quality_check", "quality_failed") or not status.get("normal_end") or status.get("returncode") != 0:
        raise ValueError(f"{folder}: case has not completed normally")
    try:
        hs, _, _, quality = checked_outputs(folder)
        valid = hs >= 0
        case = json.loads((folder / "case.json").read_text(encoding="utf-8"))
        for name in (OVERLAY_IMAGE, PREVIEW_IMAGE):
            if (folder / name).exists():
                raise FileExistsError(f"Refusing to overwrite {folder / name}")
        draw_images(folder, np.where(valid, hs, np.nan), case)
        status.pop("quality_error", None)
        status.update(status="validated", **quality)
    except (ValueError, OSError) as exc:
        status.update(status="quality_failed", quality_error=str(exc))
        dump(status_path, status)
        raise
    dump(status_path, status)
    print(f"Validated {folder}: {status['convergence_summary']}; max Hs {status['maximum_hs_m']} m")


@lru_cache(maxsize=1)
def overlay_indices(xmin, ymin, xmax, ymax, dx, dy):
    left, bottom, right, top = TO_WEB.transform_bounds(xmin, ymin, xmax, ymax, densify_pts=21)
    xx = left + (np.arange(800) + 0.5) * (right - left) / 800
    yy = top - (np.arange(800) + 0.5) * (top - bottom) / 800
    east, north = FROM_WEB.transform(*np.meshgrid(xx, yy))
    cols = np.floor((east - xmin) / dx).astype(int)
    rows = np.floor((ymax - north) / dy).astype(int)
    inside = (cols >= 0) & (cols < 200) & (rows >= 0) & (rows < 200)
    return rows, cols, inside


def draw_images(folder, hs, case):
    lake = case["lake"]
    dx, dy = lake["dx_m"], lake["dy_m"]
    xmin, ymin = lake["x0_nztm"] - dx / 2, lake["y0_nztm"] - dy / 2
    xmax, ymax = xmin + 200 * dx, ymin + 200 * dy
    rows, cols, inside = overlay_indices(xmin, ymin, xmax, ymax, dx, dy)
    sampled = np.full((800, 800), np.nan)
    sampled[inside] = hs[rows[inside], cols[inside]]
    for name in (OVERLAY_IMAGE, PREVIEW_IMAGE):
        if (folder / name).exists():
            raise FileExistsError(f"Refusing to overwrite {folder / name}")
    Image.fromarray(WAVE_COLORMAP(WAVE_NORM(np.ma.masked_invalid(sampled)), bytes=True)).save(folder / OVERLAY_IMAGE)
    fig, ax = plt.subplots(figsize=(8, 7), layout="constrained")
    image = ax.imshow(hs, extent=(xmin, xmax, ymin, ymax), origin="upper", cmap=WAVE_COLORMAP, norm=WAVE_NORM)
    if case.get("method") == "analytic_calm":
        title = f"{lake['name']}: assumed calm significant wave height\n0 m/s wind; no residual waves"
    else:
        title = (f"{lake['name']}: SWAN significant wave height\n"
                 f"{case['wind_speed_ms']} m/s from {case['wind_from_true_north_degrees']}° true")
    ax.set_title(title)
    ax.set_xlabel("NZTM easting (m)\nProvisional stationary scenario; not a safety forecast")
    ax.set_ylabel("NZTM northing (m)")
    fig.colorbar(image, ax=ax, label="Hs (m), values above 3 m clipped",
                 ticks=np.arange(0, 3.01, 0.25), format="%.2f")
    fig.savefig(folder / PREVIEW_IMAGE, dpi=130)
    plt.close(fig)


def render_existing():
    for lake_dir in MODELS.iterdir():
        if not lake_dir.is_dir() or not lake_dir.name.isdigit():
            continue
        for folder in lake_dir.iterdir():
            if not folder.is_dir() or not re.fullmatch(r"u\d{2}_d\d{3}|calm_analytic", folder.name):
                continue
            status_path = folder / "status.json"
            if not status_path.exists():
                raise ValueError(f"Case is incomplete: {folder}")
            status = json.loads(status_path.read_text(encoding="utf-8"))
            if status["status"] not in ("validated", "analytic_calm"):
                continue
            paths = [folder / OVERLAY_IMAGE, folder / PREVIEW_IMAGE]
            if all(path.is_file() for path in paths):
                continue
            if any(path.exists() for path in paths):
                raise FileExistsError(f"Partially rendered case: {folder}")
            hs = parse_block(folder / "hs.txt")
            valid = hs >= 0
            if not valid.any() or int(valid.sum()) != status["wet_output_cells"] or not np.isclose(
                np.max(hs[valid]), status["maximum_hs_m"], rtol=0, atol=1e-8
            ):
                raise ValueError(f"Case output does not match status: {folder}")
            case = json.loads((folder / "case.json").read_text(encoding="utf-8"))
            draw_images(folder, np.where(valid, hs, np.nan), case)
            print(f"Rendered supplied palette: {folder}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    subs.add_parser("prepare")
    subs.add_parser("render")
    calm = subs.add_parser("calm")
    calm.add_argument("--lake", type=int, help="Limit to one LINZ OBJECTID")
    run = subs.add_parser("run")
    run.add_argument("--lake", type=int, required=True)
    run.add_argument("--speed", type=int, required=True)
    run.add_argument("--direction", type=int, required=True)
    run.add_argument("--timeout", type=int, default=300)
    retry = subs.add_parser("retry")
    retry.add_argument("--lake", type=int, required=True)
    retry.add_argument("--speed", type=int, required=True)
    retry.add_argument("--direction", type=int, required=True)
    retry.add_argument("--timeout", type=int, default=300)
    validate = subs.add_parser("validate")
    validate.add_argument("--lake", type=int, required=True)
    validate.add_argument("--speed", type=int, required=True)
    validate.add_argument("--direction", type=int, required=True)
    level = subs.add_parser("set-level")
    level.add_argument("--lake", type=int, required=True)
    level.add_argument("--level", type=float, required=True)
    level.add_argument("--datum", required=True)
    level.add_argument("--source", required=True)
    level.add_argument("--qualification", required=True)
    level.add_argument("--approximate-datum", action="store_true",
                       help="Explicitly treat the supplied datum as approximately compatible with the bed grid")
    level.add_argument("--discrepancy-review",
                       help="Reason for proceeding despite a >10 m reference-to-highest-bed discrepancy")
    level.add_argument("--uncertainty", choices=("high", "very_high"),
                       help="Show a prominent uncertainty warning in the viewer")
    batch = subs.add_parser("batch")
    batch.add_argument("--max-cases", type=int, required=True)
    batch.add_argument("--max-seconds", type=int, required=True)
    batch.add_argument("--case-timeout", type=int, default=180)
    batch.add_argument("--lake", type=int, help="Limit the batch to one LINZ OBJECTID")
    args = parser.parse_args()
    if args.command == "prepare":
        prepare()
    elif args.command == "render":
        render_existing()
    elif args.command == "calm":
        lakes = json.loads((MODELS / "inventory.json").read_text(encoding="utf-8"))
        if args.lake is not None:
            lakes = [lake for lake in lakes if lake["objectid"] == args.lake]
            if not lakes or lakes[0]["status"] != "ready_provisional":
                raise ValueError(f"Lake {args.lake} is absent or blocked")
        for lake in lakes:
            if lake["status"] != "ready_provisional":
                continue
            folder = MODELS / str(lake["objectid"]) / "calm_analytic"
            if folder.exists():
                status = json.loads((folder / "status.json").read_text(encoding="utf-8"))
                if status.get("status") != "analytic_calm" or any(
                    not (folder / name).is_file() for name in ("hs.txt", OVERLAY_IMAGE, PREVIEW_IMAGE)
                ):
                    raise ValueError(f"Incomplete or invalid existing calm field: {folder}")
                print(f"Existing calm field retained: {folder}", flush=True)
            else:
                create_calm(lake)
    elif args.command == "set-level":
        path = MODELS / "inventory.json"
        lakes = json.loads(path.read_text(encoding="utf-8"))
        lake = next((v for v in lakes if v["objectid"] == args.lake), None)
        if lake is None:
            raise ValueError(f"Lake {args.lake} not in model inventory")
        if (MODELS / str(args.lake)).exists():
            raise ValueError("Existing cases must be preserved separately before changing this lake's level")
        if not math.isfinite(args.level):
            raise ValueError("Level must be finite")
        if not args.datum.strip() or (args.datum != lake["vertical_datum"] and not args.approximate_datum):
            raise ValueError("The datum must match the bed grid or be explicitly marked approximate")
        if not args.source.strip() or not args.qualification.strip():
            raise ValueError("A source and qualification are required")
        if args.discrepancy_review is not None and not args.discrepancy_review.strip():
            raise ValueError("Discrepancy review must not be empty")
        if (args.approximate_datum or args.discrepancy_review) and not args.uncertainty:
            raise ValueError("Approximate datums and discrepancy overrides require an uncertainty warning")
        _, _, z = verified_grid_data(lake)
        lake["reference_level"] = {"level_m": args.level, "datum": args.datum,
                                   "source": args.source, "qualification": args.qualification}
        if args.approximate_datum:
            lake["reference_level"]["datum_assumption"] = (
                f"Numerically treated as {lake['vertical_datum']} without a verified transformation"
            )
        if args.uncertainty:
            lake["reference_level"]["uncertainty"] = args.uncertainty
        lake["bed_above_reference_cells"] = int(np.sum(np.isfinite(z) & (z >= args.level)))
        lake["reference_minus_max_bed_m"] = float(args.level - np.nanmax(z))
        if args.discrepancy_review:
            lake["reference_level"]["discrepancy_review"] = args.discrepancy_review
        lake["status"] = ("blocked_level_bed_discrepancy" if lake["reference_minus_max_bed_m"] > 10 and not args.discrepancy_review
                          else "ready_provisional")
        temporary = path.with_suffix(".json.tmp")
        with temporary.open("x", encoding="utf-8") as file:
            json.dump(lakes, file, indent=2, ensure_ascii=False)
            file.write("\n")
        temporary.replace(path)
        print(f"Recorded level for {args.lake}: {lake['status']}")
    elif args.command in ("run", "retry", "validate"):
        if args.speed not in SPEEDS or args.direction not in DIRECTIONS:
            raise ValueError("Wind must use a requested speed and 30-degree direction")
        if args.speed == 0 and args.command != "validate":
            raise ValueError("Calm is an assumed zero-wave field; use the calm command, not SWAN")
        if args.command == "validate":
            direction = 0 if args.speed == 0 else args.direction
            validate_case(MODELS / str(args.lake) / f"u{args.speed:02d}_d{direction:03d}")
            return
        lakes = json.loads((MODELS / "inventory.json").read_text(encoding="utf-8"))
        lake = next((v for v in lakes if v["objectid"] == args.lake), None)
        if lake is None:
            raise ValueError(f"Lake {args.lake} not in model inventory")
        if args.command == "retry":
            if lake["status"] != "ready_provisional":
                raise ValueError(f"Lake is blocked: {lake['status']}")
            direction = 0 if args.speed == 0 else args.direction
            folder = MODELS / str(args.lake) / f"u{args.speed:02d}_d{direction:03d}"
            old_status = json.loads((folder / "status.json").read_text(encoding="utf-8"))
            if old_status["status"] not in ("failed", "timeout", "quality_failed"):
                raise ValueError("Only a failed, timed-out or quality-failed case can be retried")
            attempt = 1
            while folder.with_name(f"{folder.name}.attempt{attempt}").exists():
                attempt += 1
            folder.rename(folder.with_name(f"{folder.name}.attempt{attempt}"))
        if run_case(lake, args.speed, args.direction, args.timeout)["status"] != "validated":
            raise SystemExit(1)
    else:
        if min(args.max_cases, args.max_seconds, args.case_timeout) <= 0:
            raise ValueError("Batch limits must be positive")
        lakes = json.loads((MODELS / "inventory.json").read_text(encoding="utf-8"))
        if args.lake is not None:
            lakes = [lake for lake in lakes if lake["objectid"] == args.lake]
            if not lakes or lakes[0]["status"] != "ready_provisional":
                raise ValueError(f"Lake {args.lake} is absent or blocked")
        started = time.monotonic()
        count = 0
        failures = 0
        for speed in (10, 15, 5, 20, 25, 30):
            for direction in DIRECTIONS:
                for lake in lakes:
                    if lake["status"] != "ready_provisional":
                        continue
                    folder = MODELS / str(lake["objectid"]) / f"u{speed:02d}_d{direction:03d}"
                    remaining = args.max_seconds - (time.monotonic() - started)
                    if count >= args.max_cases or remaining < args.case_timeout:
                        print(f"Batch stopped at limit after {count} new cases; {failures} failed or timed out.")
                        if failures:
                            raise SystemExit(1)
                        return
                    if folder.exists():
                        continue
                    try:
                        status = run_case(lake, speed, direction, args.case_timeout)
                    except ValueError as exc:
                        status_path = folder / "status.json"
                        if not status_path.is_file():
                            raise
                        status = json.loads(status_path.read_text(encoding="utf-8"))
                        if status["status"] != "quality_failed":
                            raise
                        print(f"{folder}: numerical check failed: {exc}", flush=True)
                    count += 1
                    failures += status["status"] != "validated"
        print(f"Batch finished: {count} new cases; {failures} failed or timed out.")
        if failures:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
