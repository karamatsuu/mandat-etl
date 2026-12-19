"""GitHub Actions uchun alohida SQL Server LocalDB sinovi. Azure bazasiga ulanmaydi."""

from contextlib import closing
from decimal import Decimal
from pathlib import Path

from etl import ARCHIVE, check_archive, download, extract, transform
from sql_loader import refresh


def check_results(cursor):
    cursor.execute(Path("analysis.sql").read_text(encoding="utf-8"))
    groups = [tuple(row) for row in cursor.fetchall()]
    assert groups == [
        ("Grant", 28655, Decimal("9.96")),
        ("Kontrakt", 99829, Decimal("34.71")),
        ("Yiqilgan", 159113, Decimal("55.33")),
    ]
    assert sum(row[2] for row in groups) == 100
    print("Status:", groups)

    assert cursor.nextset()
    ranking = cursor.fetchall()
    assert "Payariq" in ranking[0].otm
    assert [(r.orin, r.grant_olganlar, r.ortacha_ball) for r in ranking] == [
        (1, 2, Decimal("174.55")), (2, 8, Decimal("171.84")), (3, 468, Decimal("168.84"))
    ]
    print("OTM:", ranking)

    assert cursor.nextset()
    top = cursor.fetchall()
    assert len(top) == 1 and top[0].ball == Decimal("196.90")
    assert top[0][2] == "Iqtisodiyot" and "table-secondary" in top[0][-1].split()
    # Ochiq jurnalda abituriyentning ismini chiqarmaymiz.
    print("Iqtisodiyot:", top[0].otm, top[0].ball)

    assert cursor.nextset()
    languages = [tuple(row) for row in cursor.fetchall()]
    assert languages == [
        ("O'zbekcha", 250864, 25712, Decimal("10.25")),
        ("Русский", 29056, 1469, Decimal("5.06")),
    ]
    print("Til:", languages)
    assert not cursor.nextset()


def main():
    import pyodbc

    if not ARCHIVE.exists():
        download()
    check_archive(ARCHIVE)
    raw, files, empty = extract(ARCHIVE)
    assert (files, empty, len(raw)) == (4354, 61, 1088341)
    df = transform(raw)
    del raw

    driver = next(d for d in reversed(sorted(pyodbc.drivers()))
                  if d.startswith("ODBC Driver ") and d.endswith(" for SQL Server"))
    with closing(pyodbc.connect(driver=driver, server=r"(localdb)\MandatCheck",
                                database="tempdb", trusted_connection="yes",
                                encrypt="no", autocommit=False)) as db:
        for i in (1, 2):
            count = refresh(db, df)
            assert count == len(df)
            print(f"{i}. SQL Server: {count} = DataFrame: {len(df)}", flush=True)
        with closing(db.cursor()) as cursor:
            check_results(cursor)


if __name__ == "__main__":
    main()
