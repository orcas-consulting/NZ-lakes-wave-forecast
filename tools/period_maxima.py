"""Create a compact website summary from the release's verified TPS records."""

import json
import math
import zipfile


def build_period_maxima(archive_path, expected_version):
    with zipfile.ZipFile(archive_path) as archive:
        manifest = json.loads(archive.read("data/manifest.json"))
        summary = json.loads(archive.read("data/period_provenance.json"))
    if manifest.get("data_version") != expected_version:
        raise ValueError("Period summary release does not match the pinned data version")
    lakes = manifest["lakes"]
    expected = {(lake["objectid"], f"u{speed:02d}_d{direction:03d}")
                for lake in lakes for speed in (5, 10, 15, 20, 25, 30)
                for direction in range(0, 360, 30)}
    if (len(expected) != len(lakes) * 72 or
            any(lake.get("period_quantity") != "TPS" for lake in lakes) or
            summary.get("period_quantity") != "TPS" or
            any(summary.get(name) != len(expected) for name in
                ("expected_cases", "selected_cases", "completed_cases", "validated_cases")) or
            summary.get("failed_cases") != 0):
        raise ValueError("The release does not contain a complete validated TPS library")
    cases = {}
    seen = set()
    for entry in summary["results"]:
        key = (entry["objectid"], entry["case"])
        maximum = entry.get("maximum_tp_s")
        missing = entry.get("unavailable_tp_cells")
        if (key not in expected or key in seen or entry.get("status") != "validated" or
                entry.get("period_quantity") != "TPS" or
                not isinstance(maximum, (int, float)) or isinstance(maximum, bool) or
                not math.isfinite(maximum) or maximum <= 0 or
                not isinstance(missing, int) or isinstance(missing, bool) or missing < 0):
            raise ValueError(f"Invalid or duplicate TPS case: {key}")
        seen.add(key)
        cases.setdefault(str(key[0]), {})[key[1]] = [maximum, missing]
    if seen != expected:
        raise ValueError("TPS provenance is missing cases")
    return {"data_version": expected_version, "quantity": "TPS", "units": "s", "cases": cases}
