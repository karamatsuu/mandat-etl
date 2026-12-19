# Mandat ETL

Python skripti [mandat_uzbmb_uz_2025.zip](https://github.com/thedatabek/medium/blob/main/csv/mandat_uzbmb_uz_2025.zip) ichidagi barcha CSV fayllarni bitta pandas DataFrame’ga birlashtiradi. U `Ball` qiymatlarini songa o‘giradi, `Status` ustunini qo‘shadi va `--load` berilganda natijani Azure SQL’ga yuklaydi. Arxiv nomida 2025 bo‘lsa ham, topshiriqdagi jadval nomi **`dbo.abituriyent_2024`** saqlangan.

## Asl arxiv bo‘yicha natija

| Ko‘rsatkich | Qiymat |
|---|---:|
| O‘qilgan CSV fayllar | 4 354 |
| Shundan faqat sarlavhali fayllar | 61 |
| Yozuvli fayllar | 4 293 |
| DataFrame qatorlari | **1 088 341** |
| Noyob abituriyent ID’lari | 287 597 |
| Vergul bilan yozilgan ballar | 964 907 |
| Eng kichik va eng katta ball | 56.7 – 214.8 |

Bitta abituriyent bir nechta yo‘nalishda uchraydi. Har bir tanlov alohida yozuv bo‘lgani uchun `ID` bo‘yicha qatorlar o‘chirilmaydi. Sarlavha va bo‘sh satrlar yozuv sifatida sanalmaydi.

| `TR class` tarkibidagi CSS klassi | `Status` | Qatorlar |
|---|---|---:|
| `table-success` | Grant | 28 655 |
| `table-warning` | Kontrakt | 99 829 |
| Qolgan barcha holatlar | Yiqilgan | 959 857 |

`table-success custom-border-info-imt` ikkita CSS klassidan iborat. Birinchi klass `Grant`ni bildiradi. Shu qoida `table-warning` uchun ham amal qiladi. `table-success-extra` esa boshqa klass hisoblanadi. Asl `TR class` tekshirish uchun saqlanadi.

`Ball` qiymatidagi vergul nuqtaga almashtiriladi (`110,9` → `110.9`). pandas turi `float64`, SQL turi `FLOAT(53)`. Bo‘sh, cheksiz yoki o‘qib bo‘lmaydigan ball uchrasa, dastur bazaga yozishdan oldin to‘xtaydi.

## 1. Mahalliy tekshiruv

Python 3.10–3.13 bilan loyiha papkasida quyidagi buyruqlarni bajaring. Windows’da `python3` o‘rniga `py`, virtual muhitni faollashtirish uchun PowerShell’da `.venv\Scripts\Activate.ps1` ishlating.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python etl.py
```

Skript joriy papkadan `mandat_uzbmb_uz_2025.zip` faylini qidiradi. Fayl mavjud bo‘lmasa, uni GitHub’dan oladi. Internet cheklangan bo‘lsa, yuqoridagi havoladan **Download raw file** tugmasi bilan arxivni saqlang va uning manzilini bering.

```bash
python etl.py --zip ~/Downloads/mandat_uzbmb_uz_2025.zip
```

`--load` berilmaganda skript natijalarni terminalga chiqaradi va bazaga ulanmaydi.

## 2. Azure SQL’ga yuklash

1. [Microsoft ODBC Driver 18](https://learn.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server) drayverini o‘rnating. [macOS uchun ko‘rsatma](https://learn.microsoft.com/en-us/sql/connect/odbc/linux-mac/install-microsoft-odbc-driver-sql-server-macos).
2. Azure portalida topshiriq uchun ajratilgan SQL Database’ni tanlang. Joriy IP manzilingizdan ulanishga ruxsat bo‘lishi kerak. Birinchi yuklashda jadval yaratish, keyingi yuklashlarda `TRUNCATE TABLE` uchun `ALTER`, shuningdek `INSERT` va `SELECT` huquqlari kerak.
3. **Connection strings → ODBC** bo‘limidan ulanish satrini oling. Server va baza nomlarini tekshiring. `Encrypt=yes` va `TrustServerCertificate=no` qiymatlarini ishlating.
4. `AZURE_SQL_CONNECTION_STRING` muhit o‘zgaruvchisini sozlang yoki `.env.example` nusxasini `.env` deb saqlang. Ulanish satrini faqat mahalliy `.env` ichida `AZURE_SQL_CONNECTION_STRING=` dan keyin bitta qatorda yozing. Parol, `.env`, ZIP va CSV fayllarni GitHub’ga yubormang.

```bash
python etl.py --load
```

Arxiv boshqa papkada bo‘lsa, `--zip` va `--load` ni birga ishlating. Yuklashdan oldin skript asl ZIP faylining SHA-256 nazorat summasini tekshiradi. Shu yo‘l bilan qisman olingan arxiv to‘liq jadval o‘rnini egallashining oldi olinadi.

## 3. Qayta yuklash va tekshirish

`sql_loader.py` birinchi ishga tushganda jadval yaratadi. Keyingi safar u faqat o‘zi yaratgan `CK_mandat_etl_2024_status` cheklovi bor jadvalni bo‘shatadi. Begona jadval topilsa, uni o‘zgartirmaydi.

Yozuvlar 5 000 tadan parametrli so‘rov bilan yuboriladi. Jadvalni bo‘shatish, yozish va tekshiruv bitta tranzaksiyada bajariladi. `COUNT_BIG(*)` va har bir status bo‘yicha sonlar DataFrame bilan teng bo‘lsagina `COMMIT` qilinadi. Xatoda `ROLLBACK` avvalgi holatni tiklaydi.

Azure SQL’da tekshirish uchun `python etl.py --load` buyrug‘ini ikki marta bajaring. Har safar [verify.sql](verify.sql) so‘rovlarini Query Editor yoki SSMS’da ishga tushiring. Kutiladigan jami **1 088 341** qator. Yuqoridagi sonlar asl arxivdan hisoblangan. Azure’dagi haqiqiy natijani SQL so‘rovi ko‘rsatadi.

### Testlar

```bash
python -m unittest discover -v
```

Testlar kichik sun’iy CSV fayllaridan foydalanadi. Tranzaksiya, takroriy yuklash va xatodan qaytish SQLite test bazasida tekshiriladi. SQL Server’ga xos jadval yaratish va ODBC ulanishi uchun alohida Azure tekshiruvi kerak.

### Ulanishdagi xatolar

| Xabar | Tekshiruv |
|---|---|
| `IM002` yoki `01000` | ODBC Driver 18 o‘rnatilganini va drayver nomini tekshiring. |
| `08001` yoki `HYT00` | Server, tarmoq va Azure firewall ruxsatlarini tekshiring. |
| `28000` | Tanlangan autentifikatsiya usuli va loginni tekshiring. |
| `42000` | Baza nomi va jadvalga berilgan huquqlarni tekshiring. |
