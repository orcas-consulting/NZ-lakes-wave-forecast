"""Command-line interface for the stationary lookup."""

import argparse
import csv
from datetime import datetime
import sys

from .lookup import DEFAULT_DATA, available_lakes, predict, write_netcdf


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    lakes = sub.add_parser("lakes")
    lakes.add_argument("--data", default=DEFAULT_DATA, help="Local data folder or HTTPS data URL")
    run = sub.add_parser("predict")
    run.add_argument("--data", default=DEFAULT_DATA, help="Local data folder or HTTPS data URL")
    run.add_argument("--lake", required=True, help="Exact name or LINZ OBJECTID")
    run.add_argument("--wind", required=True, help="CSV: time,wind_speed_ms,wind_from_degrees")
    run.add_argument("--output", required=True, help="New NetCDF output path")
    run.add_argument("--include-tp", action="store_true", help="Include SWAN TPS peak-period grids (requires period data)")
    args = parser.parse_args()
    if args.command == "lakes":
        for lake in available_lakes(args.data):
            print(f"{lake['objectid']}\t{lake['name']}")
        return
    with open(args.wind, encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    times = [datetime.fromisoformat(row["time"].replace("Z", "+00:00")) for row in rows]
    result = predict(args.lake, times, [float(row["wind_speed_ms"]) for row in rows],
                     [float(row["wind_from_degrees"]) for row in rows], data=args.data,
                     include_tp=args.include_tp)
    write_netcdf(result, args.output)
    print(f"Wrote {len(times)} grids for {result.lake['name']} to {args.output}")


if __name__ == "__main__":
    main()
