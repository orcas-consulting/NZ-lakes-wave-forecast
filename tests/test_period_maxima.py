import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
from period_maxima import build_period_maxima


class PeriodMaximaTests(unittest.TestCase):
    def test_summary_retains_maxima_and_unavailable_counts_and_rejects_bad_data(self):
        manifest = {"data_version": "test", "lakes": [{"objectid": 7, "period_quantity": "TPS"}]}
        results = [{"objectid": 7, "case": f"u{speed:02d}_d{direction:03d}",
                    "status": "validated", "period_quantity": "TPS",
                    "maximum_tp_s": 3.284, "unavailable_tp_cells": 2}
                   for speed in (5, 10, 15, 20, 25, 30) for direction in range(0, 360, 30)]
        summary = {"period_quantity": "TPS", "expected_cases": 72, "selected_cases": 72,
                   "completed_cases": 72, "validated_cases": 72, "failed_cases": 0, "results": results}
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "site.zip"

            def write_archive():
                with zipfile.ZipFile(path, "w") as archive:
                    archive.writestr("data/manifest.json", json.dumps(manifest))
                    archive.writestr("data/period_provenance.json", json.dumps(summary))

            write_archive()
            result = build_period_maxima(path, "test")
            self.assertEqual(result["cases"]["7"]["u05_d030"], [3.284, 2])
            with self.assertRaisesRegex(ValueError, "version"):
                build_period_maxima(path, "other")
            results[-1] = results[0]
            write_archive()
            with self.assertRaisesRegex(ValueError, "duplicate"):
                build_period_maxima(path, "test")
            results[-1] = {**results[-1], "case": "u30_d330", "maximum_tp_s": -9}
            write_archive()
            with self.assertRaisesRegex(ValueError, "Invalid"):
                build_period_maxima(path, "test")


if __name__ == "__main__":
    unittest.main()
