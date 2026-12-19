"""dbo.abituriyent_2024 jadvalini bitta tranzaksiyada to‘liq yangilash."""

from itertools import islice

import pandas as pd

# Begona jadvalni tasodifan tozalamaslik uchun nomlangan cheklovni tekshiramiz.
PREPARE = """
SET XACT_ABORT ON;
IF OBJECT_ID(N'dbo.abituriyent_2024', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.abituriyent_2024 (
        [ID] VARCHAR(16) NOT NULL,
        [F.I.SH] NVARCHAR(100) NOT NULL,
        [Ball] FLOAT(53) NOT NULL,
        [Yo'nalish] NVARCHAR(200) NOT NULL,
        [Oliy ta'lim muassasasi] NVARCHAR(250) NOT NULL,
        [Ta'lim tili] NVARCHAR(40) NOT NULL,
        [Ta'lim shakli] NVARCHAR(40) NOT NULL,
        [Batafsil] NVARCHAR(50) NOT NULL,
        [TR class] NVARCHAR(100) NOT NULL,
        [Status] NVARCHAR(10) NOT NULL,
        CONSTRAINT CK_mandat_etl_2024_status
            CHECK ([Status] IN (N'Grant', N'Kontrakt', N'Yiqilgan'))
    );
END
ELSE IF EXISTS (
    SELECT 1 FROM sys.check_constraints
    WHERE parent_object_id = OBJECT_ID(N'dbo.abituriyent_2024')
      AND name = N'CK_mandat_etl_2024_status'
)
BEGIN
    TRUNCATE TABLE dbo.abituriyent_2024;
END
ELSE
BEGIN
    THROW 51000, 'Existing table is not owned by this ETL.', 1;
END;
"""

FIELDS = [
    "ID", "F.I.SH", "Ball", "Yo'nalish", "Oliy ta'lim muassasasi",
    "Ta'lim tili", "Ta'lim shakli", "Batafsil", "TR class", "Status",
]
# Ustunlar faqat yuqoridagi doimiy ro‘yxatdan olinadi. Qiymatlar parametr orqali beriladi.
INSERT = (
    "INSERT INTO dbo.abituriyent_2024 ("
    + ", ".join(f"[{field}]" for field in FIELDS)
    + ") VALUES (" + ", ".join("?" for _ in FIELDS) + ")"
)
COUNT = "SELECT COUNT_BIG(*) FROM dbo.abituriyent_2024"
GROUPS = "SELECT [Status], COUNT_BIG(*) FROM dbo.abituriyent_2024 GROUP BY [Status]"


def refresh(connection, df: pd.DataFrame, batch_size: int = 5000) -> int:
    """Autocommit o‘chiq ulanishda jadval va DataFrame sonlarini solishtirish."""
    if connection.autocommit or df.empty or batch_size < 1:
        raise ValueError("Tranzaksiya, bo‘sh bo‘lmagan DataFrame va musbat batch_size kerak.")
    expected = df["Status"].value_counts().to_dict()
    rows = df[FIELDS].itertuples(index=False, name=None)
    cursor = connection.cursor()
    try:
        cursor.execute(PREPARE)
        cursor.fast_executemany = True
        while batch := list(islice(rows, batch_size)):
            cursor.executemany(INSERT, batch)

        cursor.execute(COUNT)
        actual = cursor.fetchone()[0]
        if actual != len(df):
            raise RuntimeError(f"Qatorlar soni farq qiladi: SQL={actual}, DataFrame={len(df)}")
        cursor.execute(GROUPS)
        if dict(cursor.fetchall()) != expected:
            raise RuntimeError("SQL va DataFrame dagi statuslar soni farq qiladi.")
        connection.commit()
        return actual
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
