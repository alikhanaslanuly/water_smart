import unittest

from analyze import DataError, build_report, confidence_interval, sign_test_p, sus_score

PARTICIPANTS = [{"participant_id": "P1", "consent": "yes"}, {"participant_id": "P2", "consent": "yes"}]


def sus_row(pid, variant, answers):
    row = {"participant_id": pid, "variant": variant}
    row.update({f"q{i + 1}": str(a) for i, a in enumerate(answers)})
    return row


def task_row(pid, variant, task, success=1, time=30, critical=0):
    return {"participant_id": pid, "variant": variant, "task_id": task, "success": str(success), "time_sec": str(time),
            "errors": "0", "assisted": "0", "critical_misinterpretation": str(critical), "seq": "6"}


class SusScoring(unittest.TestCase):
    def test_neutral_answers_give_fifty(self):
        self.assertEqual(sus_score([3] * 10), 50.0)

    def test_best_possible_gives_hundred(self):
        self.assertEqual(sus_score([5, 1, 5, 1, 5, 1, 5, 1, 5, 1]), 100.0)

    def test_worst_possible_gives_zero(self):
        self.assertEqual(sus_score([1, 5, 1, 5, 1, 5, 1, 5, 1, 5]), 0.0)

    def test_known_mixed_example(self):
        self.assertEqual(sus_score([4, 2, 4, 2, 4, 2, 4, 2, 4, 2]), 75.0)

    def test_rejects_out_of_range_and_wrong_length(self):
        with self.assertRaises(DataError):
            sus_score([6] + [3] * 9)
        with self.assertRaises(DataError):
            sus_score([3] * 9)


class Statistics(unittest.TestCase):
    def test_confidence_interval_needs_two_values(self):
        self.assertIsNone(confidence_interval([70.0])[1])

    def test_confidence_interval_uses_student_t(self):
        mean, (low, high) = confidence_interval([60.0, 70.0, 80.0])
        self.assertEqual(mean, 70.0)
        self.assertAlmostEqual(high - mean, 4.303 * 10 / 3 ** 0.5, places=3)
        self.assertAlmostEqual(mean - low, high - mean, places=6)

    def test_sign_test_exact_values(self):
        self.assertAlmostEqual(sign_test_p(4, 0), 0.125)
        self.assertAlmostEqual(sign_test_p(3, 1), 0.625)
        self.assertEqual(sign_test_p(0, 0), 1.0)


class Report(unittest.TestCase):
    def setUp(self):
        self.sus = [sus_row("P1", "full", [5, 1] * 5), sus_row("P2", "full", [3] * 10)]
        self.tasks = [
            task_row("P1", "baseline", "T3", success=0, critical=1), task_row("P1", "full", "T3"),
            task_row("P2", "baseline", "T3", success=0, critical=1), task_row("P2", "full", "T3"),
            task_row("P1", "full", "T6"),
        ]

    def test_report_contains_scores_and_paired_comparison(self):
        report = build_report(PARTICIPANTS, self.sus, self.tasks)
        self.assertIn("| full | 2 | 75.0 |", report)
        self.assertIn("Participants with both variants: 2", report)
        self.assertIn("Fewer with the full interface: 2; more: 0; equal: 0", report)
        self.assertIn("p = 0.500", report)

    def test_unknown_participant_is_rejected(self):
        with self.assertRaises(DataError):
            build_report(PARTICIPANTS, [sus_row("P9", "full", [3] * 10)], [])

    def test_missing_consent_is_rejected(self):
        with self.assertRaises(DataError):
            build_report([{"participant_id": "P1", "consent": ""}], [], [])

    def test_duplicate_observation_is_rejected(self):
        with self.assertRaises(DataError):
            build_report(PARTICIPANTS, [], [task_row("P1", "full", "T1"), task_row("P1", "full", "T1")])

    def test_full_only_task_in_baseline_is_rejected(self):
        with self.assertRaises(DataError):
            build_report(PARTICIPANTS, [], [task_row("P1", "baseline", "T7")])

    def test_seq_out_of_range_is_rejected(self):
        bad = task_row("P1", "full", "T1")
        bad["seq"] = "9"
        with self.assertRaises(DataError):
            build_report(PARTICIPANTS, [], [bad])


if __name__ == "__main__":
    unittest.main()
