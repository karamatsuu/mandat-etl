"""Mandat CSV fayllarini bitta DataFrame ga yig‘ish va Azure SQL ga yuklash."""

import argparse
import hashlib
import os
import shutil
import ssl
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen
from zipfile import BadZipFile, ZipFile

import certifi
import pandas as pd

ARCHIVE = Path("mandat_uzbmb_uz_2025.zip")
URL = f"https://github.com/thedatabek/medium/raw/refs/heads/main/csv/{ARCHIVE.name}?download="
SHA256 = "00faffb322a438e461127d389e3731a57afcfc72a44539e276a7d75e86de7d6a"
COLUMNS = [
    "ID", "F.I.SH", "Ball", "Yo'nalish", "Oliy ta'lim muassasasi",
    "Ta'lim tili", "Ta'lim shakli", "Batafsil", "TR class",
]
STATUSES = {"table-success": "Grant", "table-warning": "Kontrakt"}


def check_archive(path: Path) -> None:
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != SHA256:
        raise ValueError("ZIP nazorat summasi mos emas. Asl arxivni qayta yuklab oling.")


def download() -> None:
    """Chala yuklangan yoki Git LFS ko‘rsatkich faylini saqlamaymiz."""
    with NamedTemporaryFile(dir=ARCHIVE.parent, delete=False) as tmp:
        path = Path(tmp.name)
    try:
        context = ssl.create_default_context(cafile=certifi.where())
        with urlopen(URL, timeout=120, context=context) as response, path.open("wb") as out:
            shutil.copyfileobj(response, out)
        check_archive(path)
        path.replace(ARCHIVE)
    finally:
        path.unlink(missing_ok=True)


def extract(path: Path) -> tuple[pd.DataFrame, int, int]:
    frames = []
    with ZipFile(path) as archive:
        for item in archive.infolist():
            if item.is_dir() or not item.filename.lower().endswith(".csv"):
                continue
            with archive.open(item) as stream:
                frame = pd.read_csv(stream, dtype=str, encoding="utf-8-sig",
                                    keep_default_na=False)
            if set(frame.columns) != set(COLUMNS):
                raise ValueError(f"CSV ustunlari mos emas: {item.filename}")
            frames.append(frame)
    if not frames:
        raise ValueError("Arxivda CSV fayllari yo‘q.")
    empty_count = sum(frame.empty for frame in frames)
    return pd.concat(frames, ignore_index=True), len(frames), empty_count


def transform(raw: pd.DataFrame) -> pd.DataFrame:
    if raw.empty:
        raise ValueError("Ma’lumotlar to‘plami bo‘sh.")
    df = raw.copy()
    # HTML elementida bir vaqtning o‘zida bir nechta CSS klassi bo‘lishi mumkin.
    css = df["TR class"].str.extract(r"(?<!\S)(table-success|table-warning)(?!\S)",
                                     expand=False)
    df["Status"] = css.map(STATUSES).fillna("Yiqilgan")
    scores = df["Ball"].str.strip().str.replace(",", ".", regex=False)
    df["Ball"] = pd.to_numeric(scores, errors="coerce").astype("float64")
    invalid = df["Ball"].isna() | df["Ball"].abs().eq(float("inf"))
    if invalid.any():
        raise ValueError(f"Noto‘g‘ri yoki bo‘sh Ball qiymatlari: {invalid.sum()}")
    return df


def load_azure(df: pd.DataFrame) -> int:
    from dotenv import load_dotenv
    from sql_loader import refresh

    load_dotenv(Path(__file__).with_name(".env"), interpolate=False)
    connection_string = os.getenv("AZURE_SQL_CONNECTION_STRING", "").strip()
    if not connection_string:
        raise ValueError("AZURE_SQL_CONNECTION_STRING muhit o‘zgaruvchisini sozlang.")
    try:
        import pyodbc
    except ImportError as exc:
        raise RuntimeError("pyodbc va Microsoft ODBC Driver 18 ni o‘rnating.") from exc

    try:
        connection = pyodbc.connect(connection_string, autocommit=False, timeout=30)
        try:
            return refresh(connection, df)
        finally:
            connection.close()
    except pyodbc.Error as exc:
        # Ulanish satri, login va qator matnlari jurnalga chiqmasin.
        if "Existing table is not owned by this ETL" in str(exc):
            raise RuntimeError(
                "Bu jadval boshqa dasturda yaratilgan. Uni o‘zgartirmay, alohida baza tanlang."
            ) from None
        state = str(exc.args[0]) if exc.args else ""
        code = state if len(state) == 5 and state.isalnum() else "unknown"
        raise RuntimeError(f"SQL xatosi (SQLSTATE {code}). README ni tekshiring.") from None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip", type=Path, default=ARCHIVE, help="Mahalliy ZIP manzili")
    parser.add_argument("--load", action="store_true", help="Azure SQL jadvalini yangilash")
    args = parser.parse_args()

    if args.zip == ARCHIVE and not ARCHIVE.exists():
        print("Arxiv yuklanmoqda...", flush=True)
        download()
    if args.load or args.zip == ARCHIVE:
        check_archive(args.zip)
    raw, files, empty = extract(args.zip)
    df = transform(raw)
    del raw
    print(f"CSV: {files} (faqat sarlavha: {empty})")
    print(f"DataFrame: {len(df)} | ID (noyob): {df['ID'].nunique()}")
    print(f"Ball: {df['Ball'].dtype} | {df['Ball'].min()} ... {df['Ball'].max()}")
    print(df["Status"].value_counts().sort_index().to_string(), flush=True)
    if args.load:
        count = load_azure(df)
        print(f"COMMIT: dbo.abituriyent_2024 = {count} | DataFrame = {len(df)}")
    else:
        print("Tekshiruv tugadi. SQL bazasiga yozilmadi. Yuklash uchun --load qo‘shing.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, BadZipFile, ValueError, RuntimeError) as error:
        sys.exit(f"Xato: {error}")
