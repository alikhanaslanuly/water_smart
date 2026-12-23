import csv
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import check_delivery
import stand_logger


class FakePort:
    """Serial port that repeats one ping every 400 ms."""

    def __init__(self, distance="25.00"):
        self.t = 0
        self.distance = distance

    def readline(self):
        self.t += 400
        return f"P,{self.t},{self.distance}\r\n".encode()

    def reset_input_buffer(self):
        pass


class StandLogger(unittest.TestCase):
    def test_parse_ping(self):
        self.assertEqual(stand_logger.parse_ping("P,1200,22.40\r\n"), (1200, 22.4))
        self.assertEqual(stand_logger.parse_ping("P,1200,\n"), (1200, None))
        for line in ("# stand logger", "00,22.4", "P,12", "P,1,2.3.4", ""):
            self.assertIsNone(stand_logger.parse_ping(line))

    def test_fill_format(self):
        out = io.StringIO()
        with mock.patch("builtins.print"):
            rows = stand_logger.write_fill(out, iter([(1000, 30.0), (1400, None), (99000, 1.0)]), 35.0, 60)
        self.assertEqual(rows, 2)
        lines = list(csv.reader(io.StringIO(out.getvalue())))
        self.assertEqual(lines[0], stand_logger.FILL_COLUMNS)
        self.assertEqual(lines[1][1:], ["0", "30.00", "5.00", "true"])
        self.assertEqual(lines[2][1:], ["400", "", "", "false"])

    def test_calibration_has_50_readings_and_can_be_continued(self):
        with tempfile.TemporaryDirectory() as folder:
            args = SimpleNamespace(out=Path(folder) / "c.csv", pings=3)
            answers = [""] * 7 + [KeyboardInterrupt]
            with mock.patch("builtins.print"), mock.patch("builtins.input", side_effect=answers):
                with self.assertRaises(KeyboardInterrupt):
                    stand_logger.cmd_calibrate(args, FakePort())
            with mock.patch("builtins.print"), mock.patch("builtins.input", return_value="") as ask:
                stand_logger.cmd_calibrate(args, FakePort())
            self.assertEqual(ask.call_count, 43)
            with args.out.open(encoding="utf-8") as file:
                rows = list(csv.DictReader(file))
            self.assertEqual(len(rows), 150)
            self.assertEqual(len({(r["direction"], r["height_cm"], r["repeat"]) for r in rows}), 50)


class Reconcile(unittest.TestCase):
    def items(self, *seqs, session="s"):
        return [{"session_id": session, "seq": n} for n in seqs]

    def test_all_stored_once(self):
        self.assertTrue(check_delivery.passed(check_delivery.reconcile(self.items(1, 2, 3), "s", 3)))

    def test_missing_duplicate_and_other_session(self):
        r = check_delivery.reconcile(self.items(1, 3, 3) + self.items(2, session="old"), "s", 3)
        self.assertEqual((r["missing"], r["duplicates_in_db"], r["delivery_pct"]), ([2], 1, 66.67))
        self.assertFalse(check_delivery.passed(r))


if __name__ == "__main__":
    unittest.main()
