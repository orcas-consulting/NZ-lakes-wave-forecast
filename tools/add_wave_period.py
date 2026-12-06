"""Rerun preserved SWAN cases for TPS without changing original Hs results."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
from time import perf_counter

import numpy as np


def digest_source(folder):
    digest = hashlib.sha256()
    for name in ("INPUT", "bottom.txt", "case.json", "hs.txt", "depth.txt"):
        digest.update(name.encode("ascii"))
        digest.update((folder / name).read_bytes())
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True, help="Separate, resumable period-run directory")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--case-timeout", type=int, default=600)
    parser.add_argument("--max-cases", type=int, help="Limit selected cases for an initial solver check")
    parser.add_argument("--solver", type=Path, default=Path(r"C:\Program Files\swan\swan.exe"))
    args = parser.parse_args()
    if args.workers < 1 or args.case_timeout < 1 or (args.max_cases is not None and args.max_cases < 1):
        parser.error("Workers, timeout and case limit must be positive")
    if not args.solver.is_file():
        raise FileNotFoundError(args.solver)
    workspace = args.workspace.resolve()
    output = args.output.resolve()
    source_root = workspace / "data" / "swan_models"
    if output == source_root or source_root in output.parents:
        raise ValueError("Period runs must be outside the original model directory")
    module_path = Path(__file__).resolve().parent.parent / "reproduce" / "swan_lakes.py"
    spec = importlib.util.spec_from_file_location("period_swan_checks", module_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load SWAN validation helpers: {module_path}")
    checks = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(checks)
    lakes = json.loads((workspace / "data" / "swan_models" / "inventory.json").read_text(encoding="utf-8"))
    cases = [(lake["objectid"], f"u{speed:02d}_d{direction:03d}")
             for lake in lakes for speed in (5, 10, 15, 20, 25, 30) for direction in range(0, 360, 30)]
    expected_count = len(cases)
    if args.max_cases is not None:
        cases = cases[:args.max_cases]
    output.mkdir(parents=True, exist_ok=True)
    lock = output / "run.lock"
    with lock.open("x", encoding="ascii") as file:
        file.write(str(os.getpid()))
    solver_sha = hashlib.sha256(args.solver.read_bytes()).hexdigest()

    def run(ident, slug):
        source = workspace / "data" / "swan_models" / str(ident) / slug
        folder = output / str(ident) / slug
        started = perf_counter()
        try:
            original_status = json.loads((source / "status.json").read_text(encoding="utf-8"))
            if original_status["status"] != "validated":
                raise ValueError(f"Source case is not validated: {source}")
            fingerprint = digest_source(source)
            if folder.exists():
                status = json.loads((folder / "status.json").read_text(encoding="utf-8"))
                if (status.get("status") != "validated" or status.get("source_sha256") != fingerprint
                        or status.get("solver_sha256") != solver_sha or status.get("period_quantity") != "TPS"):
                    raise ValueError(f"Existing period run is incomplete, failed or has different inputs: {folder}")
                if hashlib.sha256((folder / "tp.txt").read_bytes()).hexdigest() != status.get("tp_sha256"):
                    raise ValueError(f"Existing period output checksum differs: {folder}")
            else:
                folder.mkdir(parents=True, exist_ok=False)
                for name in ("bottom.txt", "case.json"):
                    shutil.copy2(source / name, folder / name)
                commands = (source / "INPUT").read_text(encoding="ascii")
                if commands.count("\nCOMPUTE\n") != 1:
                    raise ValueError(f"Unrecognised source INPUT: {source}")
                if "LAYOUT 1 TPS" not in commands:
                    commands = commands.replace("\nCOMPUTE\n", "\nBLOCK 'COMPGRID' NOHEADER 'tp.txt' LAYOUT 1 TPS\nCOMPUTE\n")
                (folder / "INPUT").write_text(commands, encoding="ascii")
                case = json.loads((folder / "case.json").read_text(encoding="utf-8"))
                case.update(period_quantity="TPS", original_case=str(source), source_sha256=fingerprint)
                checks.dump(folder / "case.json", case)
                env = {**os.environ, "OMP_NUM_THREADS": "1"}
                with (folder / "stdout.txt").open("w", encoding="utf-8") as stdout:
                    result = subprocess.run([str(args.solver.resolve())], cwd=folder, env=env,
                                            stdout=stdout, stderr=subprocess.STDOUT,
                                            timeout=args.case_timeout, check=False)
                if result.returncode != 0 or not (folder / "norm_end").exists():
                    raise ValueError(f"SWAN did not terminate normally: return code {result.returncode}")
                status = {"source_sha256": fingerprint, "solver_sha256": solver_sha,
                          "seconds": perf_counter() - started, "returncode": result.returncode,
                          "normal_end": True, "period_quantity": "TPS"}
            hs, depth, tp, quality = checks.checked_outputs(folder)
            if not np.array_equal(hs, checks.parse_block(source / "hs.txt")):
                raise ValueError("Rerun Hs differs from the preserved original case")
            if not np.array_equal(depth, checks.parse_block(source / "depth.txt")):
                raise ValueError("Rerun depth differs from the preserved original case")
            if tp is None or not np.isfinite(tp).any():
                raise ValueError("No usable TPS period cells")
            status.update(quality, status="validated", hs_matches_original=True,
                          tp_sha256=hashlib.sha256((folder / "tp.txt").read_bytes()).hexdigest(),
                          minimum_tp_s=float(np.nanmin(tp)), maximum_tp_s=float(np.nanmax(tp)))
            checks.dump(folder / "status.json", status)
            return {"objectid": ident, "case": slug, **status}
        except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
            status = {"status": "failed", "period_quantity": "TPS", "error": str(exc),
                      "seconds": perf_counter() - started}
            if folder.is_dir() and not (folder / "status.json").exists():
                checks.dump(folder / "status.json", status)
            print(f"FAILED {ident}/{slug}: {exc}", flush=True)
            return {"objectid": ident, "case": slug, **status}

    try:
        results = []
        tick = perf_counter()
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures = [pool.submit(run, ident, slug) for ident, slug in cases]
            for future in as_completed(futures):
                result = future.result()
                results.append(result)
                unavailable = result.get("unavailable_tp_cells", 0)
                warning = f" ({unavailable} SWAN TPS exception cells remain missing)" if unavailable else ""
                print(f"{len(results)}/{len(cases)} {result['objectid']}/{result['case']}: {result['status']}{warning}", flush=True)
                summary = {"updated_utc": datetime.now(timezone.utc).isoformat(),
                           "period_quantity": "TPS", "expected_cases": expected_count,
                           "selected_cases": len(cases), "completed_cases": len(results),
                           "validated_cases": sum(entry["status"] == "validated" for entry in results),
                           "failed_cases": sum(entry["status"] != "validated" for entry in results),
                           "unavailable_tp_cells": sum(entry.get("unavailable_tp_cells", 0) for entry in results),
                           "workers": args.workers, "elapsed_seconds": perf_counter() - tick,
                           "results": results}
                temporary_summary = output / "summary.next.json"
                checks.dump(temporary_summary, summary)
                temporary_summary.replace(output / "summary.json")
        if any(entry["status"] != "validated" for entry in results):
            raise SystemExit("Period batch has failures; inspect summary.json and preserved logs")
    finally:
        lock.unlink()


if __name__ == "__main__":
    main()
