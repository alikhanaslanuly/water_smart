import tempfile
import unittest
from pathlib import Path

import analyze
from filters import errors, kalman, median5, moving_average5, raw


def series(levels, step=0.4):
    return [(i * step, z) for i, z in enumerate(levels)]


class Filters(unittest.TestCase):
    def test_median_ignores_one_spike_and_average_does_not(self):
        pings = series([10, 10, 16, 10, 10])
        self.assertEqual(median5(pings)[-1], 10)
        self.assertAlmostEqual(moving_average5(pings)[-1], 11.2)

    def test_missing_echo_keeps_the_previous_output(self):
        for apply in (raw, median5, moving_average5):
            self.assertEqual(apply(series([None, 10, None])), [None, 10, 10])
        self.assertIsNone(kalman(series([None, 10]), 1e-3, 0.1)[0])

    def test_kalman_settles_on_a_constant_and_follows_a_ramp(self):
        self.assertAlmostEqual(kalman(series([10.0] * 50), 1e-4, 0.1)[-1], 10, places=6)
        ramp = [5 + 0.1 * i for i in range(200)]
        self.assertAlmostEqual(kalman(series(ramp), 1e-4, 0.1)[-1], ramp[-1], places=2)

    def test_errors_by_hand(self):
        e = errors([(11, 10), (9, 10), (13, 10)])
        self.assertAlmostEqual(e["mae"], 5 / 3)
        self.assertAlmostEqual(e["rmse"], (11 / 3) ** 0.5)
        self.assertEqual((e["max"], e["bias"]), (3, 1))


class Analysis(unittest.TestCase):
    def ramp_run(self, name="run_01", rate=0.5):
        pings = series([5 + rate * 0.4 * i for i in range(100)])
        return analyze.Run(name, pings, [(0.0, 5.0), (39.6, 5 + rate * 39.6)])

    def test_median_of_five_is_two_pings_late(self):
        run = self.ramp_run()
        # The start has fewer than five pings, but the median over the run is not affected.
        self.assertAlmostEqual(analyze.lag_behind_raw(run, median5(run.pings)), 0.8, places=6)
        self.assertAlmostEqual(analyze.lag_behind_raw(run, raw(run.pings)), 0.0)

    def test_reference_is_not_extended_beyond_the_marks(self):
        run = analyze.Run("r", [], [(10, 6), (20, 8)])
        self.assertEqual(run.reference(15), 7)
        self.assertIsNone(run.reference(9))

    def test_tuning_and_evaluation_runs_do_not_overlap(self):
        runs = [self.ramp_run(f"run_{i:02d}", 0.1 * i) for i in range(1, 11)]
        tuning, evaluation = analyze.split_runs(runs)
        self.assertEqual((len(tuning), len(evaluation)), (5, 5))
        self.assertFalse({r.run_id for r in tuning} & {r.run_id for r in evaluation})

    def test_reads_stand_files_and_skips_excluded_runs(self):
        with tempfile.TemporaryDirectory() as folder:
            d = Path(folder)
            header = "ts_utc,t_ms,raw_distance_cm,raw_level_cm,sensor_ok\n"
            for name in ("run_01", "run_02", "run_03"):
                (d / f"{name}.csv").write_text(header + "x,0,30.00,5.00,true\nx,400,,,false\n")
            (d / "marks.csv").write_text("run_id,mark_cm,t_ms\nrun_01,6,1000\nrun_01,5,0\nrun_02,5,0\nrun_02,6,9\n")
            (d / "runs.csv").write_text("run_id,date,fill_rate_l_min,start_cm,end_cm,sensor,ref_height_cm,air_temp_c,notes\n"
                                        "run_01,,,,,,,,\nrun_02,,,,,,,,exclude: the ruler moved\n")
            runs, skipped = analyze.load_runs(d)
            self.assertEqual([r.run_id for r in runs], ["run_01"])
            self.assertEqual(runs[0].pings, [(0.0, 5.0), (0.4, None)])
            self.assertEqual(runs[0].marks, [(0.0, 5.0), (1.0, 6.0)])
            self.assertEqual(len(skipped), 2)

    def test_simulation_is_labelled_and_nothing_is_reported_without_data(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "out"
            self.assertEqual(analyze.main(["--simulate", "--out", str(out)]), 0)
            self.assertIn("not measurements", (out / "summary.md").read_text(encoding="utf-8"))
            self.assertIn("(simulation)", (out / "errors.svg").read_text(encoding="utf-8"))
            empty = Path(folder) / "stand"
            empty.mkdir()
            (empty / "marks.csv").write_text("run_id,mark_cm,t_ms\n")
            (empty / "runs.csv").write_text("run_id,notes\n")
            self.assertEqual(analyze.main(["--ref-height", "35", "--calibration", str(empty / "no.csv"),
                                           "--stand-dir", str(empty), "--out", str(out / "x")]), 1)
            self.assertFalse((out / "x").exists())


if __name__ == "__main__":
    unittest.main()
