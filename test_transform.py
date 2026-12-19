import csv
import io
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

import pandas as pd

from etl import extract, transform


HEADERS = [
    "ID", "F.I.SH", "Ball", "Yo'nalish", "Oliy ta'lim muassasasi",
    "Ta'lim tili", "Ta'lim shakli", "Batafsil", "TR class",
]


def row(score, css, course="Dasturlash"):
    return ["1234567", "TEST A. B.", score, course, "Test universiteti",
            "O‘zbekcha", "Kunduzgi", "Batafsil", css]


def csv_data(*rows):
    stream = io.StringIO()
    csv.writer(stream).writerows([HEADERS, *rows])
    return stream.getvalue()


class MandatTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "test.zip"

    def test_collect_all_files_and_preserve_multiple_choices(self):
        with ZipFile(self.path, "w") as archive:
            archive.writestr("a.csv", csv_data(row("110,9", "table-success")))
            archive.writestr("nested/b.CSV", csv_data(row("110.9", "table-warning", "IT")))
            archive.writestr("empty.csv", csv_data())
            archive.writestr("notes.txt", "ignore")

        raw, files, empty = extract(self.path)
        self.assertEqual((files, empty, len(raw)), (3, 1, 2))
        clean = transform(raw)
        self.assertEqual(clean["ID"].nunique(), 1)
        self.assertCountEqual(clean["Yo'nalish"], ["Dasturlash", "IT"])
        self.assertEqual(clean["Ball"].dtype, "float64")
        self.assertEqual(clean["Ball"].tolist(), [110.9, 110.9])
        self.assertCountEqual(clean["Status"], ["Grant", "Kontrakt"])

    def test_whole_css_classes(self):
        cases = {
            "table-success custom-border-info-imt": "Grant",
            "custom-border-info-imt table-warning": "Kontrakt",
            "table-secondary": "Yiqilgan",
            "table-danger": "Yiqilgan",
            "table-success-extra": "Yiqilgan",
            "": "Yiqilgan",
        }
        raw = pd.DataFrame([row("100", css) for css in cases], columns=HEADERS)
        self.assertEqual(transform(raw)["Status"].tolist(), list(cases.values()))

    def test_reject_invalid_scores(self):
        for score in ("", "abc", "110,9,2"):
            with self.subTest(score=score), self.assertRaises(ValueError):
                transform(pd.DataFrame([row(score, "table-success")], columns=HEADERS))

    def test_reject_missing_column(self):
        with ZipFile(self.path, "w") as archive:
            archive.writestr("broken.csv", "ID,Ball\n1234567,100\n")
        with self.assertRaises(ValueError):
            extract(self.path)

    def test_reject_archive_without_csv(self):
        with ZipFile(self.path, "w") as archive:
            archive.writestr("notes.txt", "ignore")
        with self.assertRaises(ValueError):
            extract(self.path)


if __name__ == "__main__":
    unittest.main()
