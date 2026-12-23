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
from run_pilot import excluded_runs, load_stand_dataset, run, thin_out


class TestH2EarlyWarning(unittest.TestCase):
    def test_raw_stand_pings_become_readings_every_5_s(self):
        pings = [Sample(i * 0.4, 5.0 + i * 0.01, True) for i in range(100)]
        pings[25] = Sample(10.0, 50.0, True)  # spike in the window of the reading at 10 s
        rec = thin_out(Recording("run_01", "test", "stand", "", tuple(pings)))
        self.assertEqual(len(rec.samples), 7)
        for a, b in zip(rec.samples, rec.samples[1:]):
            self.assertAlmostEqual(b.t_s - a.t_s, 5.0, delta=0.41)
        self.assertTrue(all(s.level_cm < 7 for s in rec.samples))

    def test_lost_echo_gives_an_invalid_reading(self):
        pings = tuple(Sample(i * 0.4, None if 20 <= i <= 26 else 5.0, not 20 <= i <= 26) for i in range(60))
        rec = thin_out(Recording("run_01", "test", "stand", "", pings))
        self.assertEqual([s.sensor_ok for s in rec.samples], [True, False, True, True])

    def test_recording_with_5_s_step_is_not_changed(self):
        rec = Recording("r", "test", "stand", "", tuple(Sample(i * 5.0, 5.0, True) for i in range(10)))
        self.assertIs(thin_out(rec), rec)

    def test_stand_run_is_excluded_and_does_not_touch_the_pilot(self):
        with tempfile.TemporaryDirectory() as tmp:
            stand = Path(tmp) / "stand"
            stand.mkdir()
            header = "ts_utc,t_ms,raw_distance_cm,raw_level_cm,sensor_ok\n"
            for n in range(1, 6):
                rows = "".join(f",{i * 400},,{5 + i * 0.03 * n:.2f},true\n" for i in range(400))
                (stand / f"run_{n:02d}.csv").write_text(header + rows, encoding="utf-8")
            (stand / "runs.csv").write_text("run_id,notes\nrun_01,exclude: ruler moved\nrun_02,\n", encoding="utf-8")
            self.assertEqual(excluded_runs(stand), ["run_01"])
            train, test = load_stand_dataset(stand)
            self.assertEqual([r.run_id for r in train + test], ["run_02", "run_03", "run_04", "run_05"])
            base = Path(tmp) / "base"
            run(input_dir=stand, base_dir=base)
            summary = (base / "results" / "stand" / "pilot-summary.md").read_text(encoding="utf-8")
            self.assertIn("False alarms are not measured", summary)
            self.assertNotIn("simulator pilot only", summary)
            self.assertFalse((base / "results" / "pilot-summary.md").exists())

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
