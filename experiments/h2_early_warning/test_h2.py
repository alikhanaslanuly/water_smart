import tempfile
import unittest
from pathlib import Path

from h2_models import (
    Recording,
    Sample,
    first_alert_holt,
    first_alert_linear_trend,
    first_alert_threshold,
    load_recording_csv,
)
from run_pilot import run


class TestH2EarlyWarning(unittest.TestCase):
    def test_loads_physical_stand_csv_format(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "run_01.csv"
            p.write_text(
                "ts_utc,t_ms,raw_distance_cm,raw_level_cm,sensor_ok\n"
                "2026-12-24T10:00:00Z,0,25.0,10.0,true\n"
                "2026-12-24T10:00:05Z,5000,23.5,11.5,false\n"
                "2026-12-24T10:00:10Z,10000,21.0,14.0,true\n",
                encoding="utf-8",
            )
            rec = load_recording_csv(p, split="test", source="stand")
            self.assertEqual(len(rec.samples), 3)
            self.assertEqual(rec.samples[0].t_s, 0.0)
            self.assertEqual(rec.samples[0].level_cm, 10.0)
            self.assertFalse(rec.samples[1].sensor_ok)
            self.assertIsNone(rec.samples[1].level_cm)
            self.assertEqual(rec.samples[2].t_s, 10.0)
            self.assertEqual(rec.samples[2].level_cm, 14.0)

    def test_excludes_invalid_samples_from_alerts(self):
        rec = Recording(
            run_id="fault_spike",
            split="test",
            source="simulation",
            scenario="fault",
            samples=(
                Sample(0.0, 10.0, True),
                Sample(5.0, None, False),
                Sample(10.0, 10.2, True),
            ),
        )
        self.assertIsNone(first_alert_threshold(rec))
        self.assertIsNone(first_alert_linear_trend(rec))
        self.assertIsNone(first_alert_holt(rec))

    def test_pilot_run_produces_disjoint_split_and_artifacts(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            out = run(base_dir=base)
            payload = out["payload"]
            train_ids = set(payload["train_runs"])
            test_ids = set(payload["test_runs"])
            self.assertEqual(len(train_ids & test_ids), 0)
            self.assertGreaterEqual(len(train_ids), 6)
            self.assertGreaterEqual(len(test_ids), 8)
            self.assertTrue((base / "results" / "pilot-summary.md").exists())
            self.assertTrue((base / "results" / "pilot-summary.json").exists())
            self.assertTrue((base / "results" / "pilot-comparison.svg").exists())
            self.assertTrue((base / "results" / "pilot-trajectory-example.svg").exists())
            svg = (base / "results" / "pilot-comparison.svg").read_text(encoding="utf-8")
            self.assertIn("pilot, simulation", svg)


if __name__ == "__main__":
    unittest.main()
