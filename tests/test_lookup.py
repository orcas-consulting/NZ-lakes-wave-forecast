import hashlib
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import netCDF4
import numpy as np

from nz_lake_waves import available_lakes, predict, write_netcdf


class LookupTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "lookup").mkdir()
        cube = np.empty((6, 12, 200, 200), dtype=np.float32)
        for i in range(6):
            for j in range(12):
                cube[i, j] = i * 12 + j + 1
        cube[:, :, 0, 0] = np.nan
        calm = np.zeros((200, 200), dtype=np.float32)
        calm[0, 0] = np.nan
        path = self.root / "lookup" / "7.npz"
        np.savez_compressed(path, hs=cube, calm=calm, x=np.arange(200), y=np.arange(199, -1, -1))
        lake = {"objectid": 7, "name": "Test Lake", "reference_level": {"level_m": 10},
                "lookup_sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        manifest = {"schema_version": 1, "data_version": "test", "crs": {"grid_mapping_name": "transverse_mercator"},
                    "lakes": [lake, {**lake, "objectid": 8}]}
        (self.root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        self.time = datetime(2026, 1, 1, tzinfo=timezone.utc)

    def tearDown(self):
        self.tmp.cleanup()

    def test_rounding_calm_wrap_and_mask(self):
        result = predict(7, [self.time + timedelta(hours=i) for i in range(3)],
                         [2.4, 7.5, 5], [0, 15, 360], data=self.root)
        self.assertEqual(result.hs_m.shape, (3, 200, 200))
        self.assertEqual(result.hs_m[0, 1, 1], 0)
        self.assertEqual(result.hs_m[1, 1, 1], 14)
        self.assertEqual(result.hs_m[2, 1, 1], 1)
        self.assertTrue(np.isnan(result.hs_m[:, 0, 0]).all())
        self.assertEqual(result.data_version, "test")

    def test_invalid_inputs_and_ambiguous_names_fail(self):
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            predict("Test Lake", [self.time], [5], [0], data=self.root)
        for speed, direction in [(31, 0), (float("nan"), 0), (5, 361), (5, float("nan"))]:
            with self.subTest(speed=speed, direction=direction), self.assertRaises(ValueError):
                predict(7, [self.time], [speed], [direction], data=self.root)
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            predict(7, [self.time.replace(tzinfo=None)], [5], [0], data=self.root)
        with self.assertRaisesRegex(ValueError, "strictly increasing"):
            predict(7, [self.time, self.time], [5, 5], [0, 0], data=self.root)
        self.assertEqual(len(available_lakes(self.root)), 2)

    def test_corrupted_data_is_rejected(self):
        path = self.root / "lookup" / "7.npz"
        path.write_bytes(b"corrupt")
        with self.assertRaisesRegex(ValueError, "Checksum mismatch"):
            predict(7, [self.time], [5], [0], data=self.root)

    def test_peak_period_requires_period_data(self):
        with self.assertRaisesRegex(ValueError, "no SWAN TPS"):
            predict(7, [self.time], [5], [0], data=self.root, include_tp=True)

    def test_peak_period_uses_same_case_and_is_undefined_for_calm(self):
        path = self.root / "lookup" / "7.npz"
        with np.load(path) as archive:
            arrays = {name: archive[name] for name in archive.files}
        arrays["tp"] = arrays["hs"] / 10 + 1
        arrays["tp"][:, :, 0, 1] = np.nan
        np.savez_compressed(path, **arrays)
        manifest_path = self.root / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["lakes"][0].update(period_quantity="TPS", lookup_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        result = predict(7, [self.time + timedelta(hours=i) for i in range(3)],
                         [2.4, 7.5, 5], [0, 15, 360], data=self.root, include_tp=True)
        self.assertTrue(np.isnan(result.tp_s[0]).all())
        self.assertAlmostEqual(result.tp_s[1, 1, 1], 2.4, places=6)
        self.assertAlmostEqual(result.tp_s[2, 1, 1], 1.1, places=6)
        self.assertTrue(np.isnan(result.tp_s[:, 0, 0]).all())
        self.assertTrue(np.isnan(result.tp_s[1:, 0, 1]).all())
        self.assertTrue(np.isfinite(result.hs_m[1:, 0, 1]).all())
        out = self.root / "periods.nc"
        write_netcdf(result, out)
        with netCDF4.Dataset(str(out)) as ds:
            self.assertEqual(ds["peak_wave_period"].units, "s")
            self.assertEqual(ds["peak_wave_period"].swan_quantity, "TPS")
            self.assertTrue(ds["peak_wave_period"][0].mask.all())
            self.assertTrue(ds["peak_wave_period"][1:, 0, 1].mask.all())
            np.testing.assert_allclose(ds["peak_wave_period"][1:, 1, 1], result.tp_s[1:, 1, 1])
        wind = self.root / "wind.csv"
        wind.write_text("time,wind_speed_ms,wind_from_degrees\n2026-01-01T00:00:00Z,5,360\n")
        cli_output = self.root / "cli_periods.nc"
        subprocess.run(
            [sys.executable, "-m", "nz_lake_waves", "predict", "--lake", "7",
             "--wind", str(wind), "--output", str(cli_output), "--data", str(self.root),
             "--include-tp"], capture_output=True, check=True,
        )
        with netCDF4.Dataset(str(cli_output)) as ds:
            self.assertEqual(ds["peak_wave_period"].swan_quantity, "TPS")
            self.assertAlmostEqual(float(ds["peak_wave_period"][0, 1, 1]), 1.1, places=6)

    def test_cli_writes_maori_names_with_ascii_parent_encoding(self):
        manifest_path = self.root / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["lakes"][0]["name"] = "Taupō"
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        env = {**os.environ, "PYTHONIOENCODING": "ascii"}
        result = subprocess.run(
            [sys.executable, "-m", "nz_lake_waves", "lakes", "--data", str(self.root)],
            env=env, capture_output=True, check=True,
        )
        self.assertIn("Taupō", result.stdout.decode("utf-8"))

    def test_netcdf_has_coordinates_times_and_missing_mask(self):
        result = predict(7, [self.time], [5], [0], data=self.root)
        out = self.root / "result.nc"
        write_netcdf(result, out)
        with netCDF4.Dataset(str(out)) as ds:
            self.assertEqual(ds.variables["significant_wave_height"].shape, (1, 200, 200))
            self.assertTrue(ds.variables["significant_wave_height"][0, 0, 0].mask)
            self.assertEqual(ds.variables["x"][0], 0)
            self.assertEqual(ds.variables["y"][0], 199)
            self.assertEqual(ds.variables["time"][0], self.time.timestamp())
            self.assertEqual(ds.variables["crs"].grid_mapping_name, "transverse_mercator")
        with self.assertRaises(OSError):
            write_netcdf(result, out)


if __name__ == "__main__":
    unittest.main()
