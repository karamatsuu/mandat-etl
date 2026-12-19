"""Tranzaksiya va qayta yuklashni vaqtinchalik SQLite bazasida tekshirish."""

import sqlite3
import unittest

import pandas as pd

from etl import COLUMNS, transform
from sql_loader import FIELDS, PREPARE, refresh
from test_transform import row


class LocalConnection:
    """Test adapteri SQL Server ga xos buyruqlarni SQLite uchun moslaydi."""

    autocommit = False

    def __init__(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("ATTACH DATABASE ':memory:' AS dbo")
        columns = ", ".join(f"[{col}]" for col in FIELDS)
        self.db.execute(f"CREATE TABLE dbo.abituriyent_2024 ({columns})")
        self.commit = self.db.commit
        self.rollback = self.db.rollback

    def cursor(self):
        return LocalCursor(self.db)


class LocalCursor:
    def __init__(self, db):
        self.cursor = db.cursor()
        self.executemany = self.cursor.executemany
        self.fetchone = self.cursor.fetchone
        self.fetchall = self.cursor.fetchall
        self.close = self.cursor.close

    def execute(self, sql):
        if sql == PREPARE:
            sql = "DELETE FROM dbo.abituriyent_2024"
        return self.cursor.execute(sql.replace("COUNT_BIG(", "COUNT("))


class LoadTests(unittest.TestCase):
    def setUp(self):
        self.conn = LocalConnection()
        self.addCleanup(self.conn.db.close)
        self.df = transform(pd.DataFrame([
            row("110,9", "table-success"),
            row("83", "table-warning", "Tarix"),
            row("61.4", "table-danger", "Matematika"),
        ], columns=COLUMNS))

    def stored(self):
        return self.conn.db.execute(
            "SELECT [ID], [Ball], [Status] FROM dbo.abituriyent_2024 ORDER BY [Ball]"
        ).fetchall()

    def test_repeat_refresh_preserves_row_count_and_choices(self):
        for _ in range(2):
            self.assertEqual(refresh(self.conn, self.df, batch_size=2), 3)
            self.assertEqual(self.stored(), [
                ("1234567", 61.4, "Yiqilgan"), ("1234567", 83.0, "Kontrakt"),
                ("1234567", 110.9, "Grant"),
            ])

    def test_failure_in_second_batch_restores_previous_data(self):
        refresh(self.conn, self.df.iloc[:1])
        before = self.stored()
        self.conn.db.execute("""
            CREATE TRIGGER dbo.block_low_score BEFORE INSERT ON abituriyent_2024
            WHEN NEW.Ball < 70 BEGIN SELECT RAISE(ABORT, 'test failure'); END
        """)
        with self.assertRaises(sqlite3.IntegrityError):
            refresh(self.conn, self.df, batch_size=2)
        self.assertEqual(self.stored(), before)

    def test_missing_row_forces_rollback(self):
        refresh(self.conn, self.df.iloc[:1])
        before = self.stored()
        self.conn.db.execute("""
            CREATE TRIGGER dbo.skip_row BEFORE INSERT ON abituriyent_2024
            WHEN NEW.Ball < 70 BEGIN SELECT RAISE(IGNORE); END
        """)
        with self.assertRaisesRegex(RuntimeError, "Qatorlar"):
            refresh(self.conn, self.df)
        self.assertEqual(self.stored(), before)

    def test_wrong_status_forces_rollback(self):
        self.conn.db.execute("""
            CREATE TRIGGER dbo.change_status AFTER INSERT ON abituriyent_2024
            BEGIN UPDATE abituriyent_2024 SET Status='Yiqilgan'; END
        """)
        with self.assertRaisesRegex(RuntimeError, "statuslar"):
            refresh(self.conn, self.df)
        self.assertEqual(self.stored(), [])

    def test_reject_empty_dataset_or_autocommit(self):
        with self.assertRaises(ValueError):
            refresh(self.conn, self.df.iloc[:0])
        self.conn.autocommit = True
        with self.assertRaises(ValueError):
            refresh(self.conn, self.df)


if __name__ == "__main__":
    unittest.main()
