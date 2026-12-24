import tempfile
import unittest
import zipfile
from datetime import datetime
from pathlib import Path

import archive

START = datetime(2026, 3, 1, 8)


def series(values):
    return {START + k * archive.STEP: float(v) for k, v in enumerate(values)}


def cell(ref, text):
    return f'<c r="{ref}" t="inlineStr"><is><t>{text}</t></is></c>'


class ArchiveTest(unittest.TestCase):
    def test_flat_level_has_no_error(self):
        result = archive.evaluate(series([100] * 10))
        self.assertEqual((result["mae_same_as_today_cm"], result["mae_linear_trend_cm"]), (0, 0))

    def test_steady_rise_is_predicted_by_the_trend_only(self):
        result = archive.evaluate(series(range(0, 100, 5)))
        self.assertEqual(result["mae_same_as_today_cm"], 10)
        self.assertEqual(result["mae_linear_trend_cm"], 0)

    def test_gap_is_skipped_and_not_filled(self):
        data = series([100] * 12)
        full = archive.evaluate(data)["pairs"]
        del data[START + 5 * archive.STEP]
        self.assertLess(archive.evaluate(data)["pairs"], full)

    def test_reads_a_workbook(self):
        header = "".join(cell(c + "1", t) for c, t in zip("ABCDE", ["river_name", "post", "date", "time", "level"]))
        row = "".join(cell(c + "2", t) for c, t in zip("ABCDE", ["Test", "1", "2026-03-01", "08:00", "150"]))
        sheet = f'<worksheet xmlns="{archive.NS[1:-1]}"><sheetData><row>{header}</row><row>{row}</row></sheetData></worksheet>'
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "book.xlsx"
            with zipfile.ZipFile(path, "w") as book:
                book.writestr("xl/worksheets/sheet1.xml", sheet)
            self.assertEqual(archive.levels(archive.read_rows(path)), {START: 150.0})

    def test_duplicate_reading_is_an_error(self):
        row = {"A": "Test", "C": "2026-03-01", "D": "08:00", "E": "150"}
        with self.assertRaises(ValueError):
            archive.levels([{"A": "river_name"}, row, row])


if __name__ == "__main__":
    unittest.main()
