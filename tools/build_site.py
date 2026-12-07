"""Assemble a size-limited Pages artifact from pinned release archives."""

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import zipfile

from period_maxima import build_period_maxima


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    repo = Path(__file__).resolve().parent.parent
    expected = json.loads((repo / "data_release.json").read_text(encoding="utf-8"))
    archives = [args.archives / "site-data.zip", args.archives / "lookup.zip"]
    total = 0
    names = set()
    for path in archives:
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected["assets"][path.name]["sha256"]:
            raise ValueError(f"Release checksum mismatch: {path}")
        with zipfile.ZipFile(path) as archive:
            for entry in archive.infolist():
                member = PurePosixPath(entry.filename)
                if (not member.parts or member.is_absolute() or ".." in member.parts
                        or "\\" in entry.filename or member.parts[0] != "data"):
                    raise ValueError(f"Unsafe archive entry: {entry.filename}")
                if member in names:
                    raise ValueError(f"Duplicate archive entry: {entry.filename}")
                names.add(member)
                total += entry.file_size
    if total > 900_000_000:
        raise ValueError(f"Extracted release exceeds 900 MB budget: {total}")
    if PurePosixPath("data/period-maxima.json") in names:
        raise ValueError("Release contains an unexpected generated period summary")
    maxima = build_period_maxima(args.archives / "site-data.zip", expected["version"])
    shutil.copytree(repo / "site", args.output)
    for path in archives:
        with zipfile.ZipFile(path) as archive:
            archive.extractall(args.output)
    (args.output / "data" / "period-maxima.json").write_text(
        json.dumps(maxima, separators=(",", ":"), allow_nan=False) + "\n", encoding="utf-8"
    )
    size = sum(path.stat().st_size for path in args.output.rglob("*") if path.is_file())
    if size > 900_000_000:
        raise ValueError(f"Site exceeds 900 MB budget: {size}")
    print(f"Built site: {size} bytes, data version {expected['version']}")


if __name__ == "__main__":
    main()
