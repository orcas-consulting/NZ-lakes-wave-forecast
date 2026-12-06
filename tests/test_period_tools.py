import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


TOOLS = Path(__file__).resolve().parent.parent / "tools"


class PeriodToolTests(unittest.TestCase):
    def test_reruns_reject_output_inside_original_models(self):
        with tempfile.TemporaryDirectory() as temp:
            workspace = Path(temp)
            output = workspace / "data" / "swan_models" / "periods"
            result = subprocess.run(
                [sys.executable, str(TOOLS / "add_wave_period.py"), "--workspace", str(workspace),
                 "--output", str(output), "--solver", sys.executable],
                capture_output=True, text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("outside the original model directory", result.stderr)
            self.assertFalse(output.exists())

    def test_packaging_rejects_partial_period_batch_without_creating_release(self):
        with tempfile.TemporaryDirectory() as temp:
            workspace = Path(temp)
            models = workspace / "data" / "swan_models"
            models.mkdir(parents=True)
            (models / "inventory.json").write_text(json.dumps([{"objectid": 7}]))
            periods = workspace / "periods"
            periods.mkdir()
            (periods / "summary.json").write_text(json.dumps({
                "period_quantity": "TPS", "expected_cases": 72, "selected_cases": 1,
                "validated_cases": 1, "failed_cases": 0,
            }))
            output = workspace / "release"
            result = subprocess.run(
                [sys.executable, str(TOOLS / "package_data.py"), "--workspace", str(workspace),
                 "--output", str(output), "--version", "test", "--period-data", str(periods)],
                capture_output=True, text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("TPS batch is incomplete", result.stderr)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
