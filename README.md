# Mandat natijalari

[1-topshiriq · Ma’lumotlarni tozalash va yuklash](#1-topshiriq) · [2-topshiriq · SQL tahlili](#2-topshiriq) · [analysis.sql](analysis.sql)

## 1-topshiriq

Python skripti [mandat_uzbmb_uz_2025.zip](https://github.com/thedatabek/medium/blob/main/csv/mandat_uzbmb_uz_2025.zip) ichidagi barcha CSV fayllarni bitta pandas DataFrame’ga birlashtiradi. U `Ball` qiymatlarini songa o‘giradi, `Status` ustunini qo‘shadi va `--load` berilganda natijani Azure SQL’ga yuklaydi. Arxiv nomida 2025 bo‘lsa ham, topshiriqdagi jadval nomi **`dbo.abituriyent_2024`** saqlangan.

### Asl arxiv bo‘yicha natija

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

### 1. Mahalliy tekshiruv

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

### 2. Azure SQL’ga yuklash

1. [Microsoft ODBC Driver 18](https://learn.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server) drayverini o‘rnating. [macOS uchun ko‘rsatma](https://learn.microsoft.com/en-us/sql/connect/odbc/linux-mac/install-microsoft-odbc-driver-sql-server-macos).
2. Azure portalida topshiriq uchun ajratilgan SQL Database’ni tanlang. Joriy IP manzilingizdan ulanishga ruxsat bo‘lishi kerak. Birinchi yuklashda jadval yaratish, keyingi yuklashlarda `TRUNCATE TABLE` uchun `ALTER`, shuningdek `INSERT` va `SELECT` huquqlari kerak.
3. **Connection strings → ODBC** bo‘limidan ulanish satrini oling. Server va baza nomlarini tekshiring. `Encrypt=yes` va `TrustServerCertificate=no` qiymatlarini ishlating.
4. `AZURE_SQL_CONNECTION_STRING` muhit o‘zgaruvchisini sozlang yoki `.env.example` nusxasini `.env` deb saqlang. Ulanish satrini faqat mahalliy `.env` ichida `AZURE_SQL_CONNECTION_STRING=` dan keyin bitta qatorda yozing. Parol, `.env`, ZIP va CSV fayllarni GitHub’ga yubormang.

```bash
python etl.py --load
```

Arxiv boshqa papkada bo‘lsa, `--zip` va `--load` ni birga ishlating. Yuklashdan oldin skript asl ZIP faylining SHA-256 nazorat summasini tekshiradi. Shu yo‘l bilan qisman olingan arxiv to‘liq jadval o‘rnini egallashining oldi olinadi.

### 3. Qayta yuklash va tekshirish

`sql_loader.py` birinchi ishga tushganda jadval yaratadi. Keyingi safar u faqat o‘zi yaratgan `CK_mandat_etl_2024_status` cheklovi bor jadvalni bo‘shatadi. Begona jadval topilsa, uni o‘zgartirmaydi.

Yozuvlar 5 000 tadan parametrli so‘rov bilan yuboriladi. Jadvalni bo‘shatish, yozish va tekshiruv bitta tranzaksiyada bajariladi. `COUNT_BIG(*)` va har bir status bo‘yicha sonlar DataFrame bilan teng bo‘lsagina `COMMIT` qilinadi. Xatoda `ROLLBACK` avvalgi holatni tiklaydi.

Azure SQL’da tekshirish uchun `python etl.py --load` buyrug‘ini ikki marta bajaring. Har safar [verify.sql](verify.sql) so‘rovlarini Query Editor yoki SSMS’da ishga tushiring. Kutiladigan jami **1 088 341** qator. Yuqoridagi sonlar asl arxivdan hisoblangan. Azure’dagi haqiqiy natijani SQL so‘rovi ko‘rsatadi.

### Testlar

```bash
python -m unittest discover -v
```

10 ta avtomatik test kichik sun’iy CSV fayllari va vaqtinchalik SQLite bazasidan foydalanadi. Ular orasida qayta yuklash va xato yuz berganda avvalgi ma’lumotlarni tiklash sinovlari bor.

[SQL Server sinovi](https://github.com/karamatsuu/mandat-etl/actions/runs/50519683390) to‘liq arxivni ODBC orqali vaqtinchalik SQL Server Express LocalDB bazasiga ikki marta yukladi. Har ikkala safar ham jadvalda 1 088 341 ta qator qoldi. Sinovni takrorlash uchun GitHub’da **Actions → Mandat SQL Server check → Run workflow** ni tanlang. Bu sinov Azure bazasiga ulanmaydi.

### Ulanishdagi xatolar

| Xabar | Tekshiruv |
|---|---|
| `IM002` yoki `01000` | ODBC Driver 18 o‘rnatilganini va drayver nomini tekshiring. |
| `08001` yoki `HYT00` | Server, tarmoq va Azure firewall ruxsatlarini tekshiring. |
| `28000` | Tanlangan autentifikatsiya usuli va loginni tekshiring. |
| `42000` | Baza nomi va jadvalga berilgan huquqlarni tekshiring. |

## 2-topshiriq

**[To‘rtta SQL so‘rovi](analysis.sql)** · [SQL Server sinovi va natijalari](https://github.com/karamatsuu/mandat-etl/actions/runs/50519683390/job/155882021242) · [Jadvalni tekshirish](verify.sql)

SSMS yoki Azure SQL Query Editor’da `dbo.abituriyent_2024` jadvali yuklangan bazani tanlang va `analysis.sql` faylini ishga tushiring. Har bir so‘rovni alohida ham bajarish mumkin. Uchinchi so‘rovda `DECLARE` qatorini ham tanlang.

### 1. Abituriyentlarning necha foizi o‘qishga kirdi?

[1-so‘rov](analysis.sql#L3-L35) · Arxivda 1 088 341 ta tanlov va 287 597 ta noyob ID bor. Bitta abituriyent bir yo‘nalishda grant olsa, qolgan tanlovlari uning yakuniy natijasini o‘zgartirmaydi. Hisobda avval grant, keyin kontrakt tekshiriladi.

| Yakuniy status | Abituriyentlar | Ulush |
|---|---:|---:|
| Grant | 28 655 | 9,96% |
| Kontrakt | 99 829 | 34,71% |
| Yiqilgan | 159 113 | 55,33% |
| **Jami** | **287 597** | **100,00%** |

**Xulosa.** 128 484 nafar abituriyent kamida bitta tanlovda o‘qishga kirgan. Qabul qilinganlarning 99 829 nafari kontrakt asosida o‘qish imkonini olgan.

*Yaxlitlash.* Ulushlar alohida yaxlitlansa, jami 99,99% chiqadi. Eng katta qoldiq usuli bilan qolgan 0,01 foiz punkti «Yiqilgan» guruhiga berildi. Abituriyentlar soni o‘zgarmadi.

### 2. Grant olganlarning o‘rtacha bali qayerda eng yuqori?

[2-so‘rov](analysis.sql#L37-L55) · OTM nomlari manbadagi kabi alohida guruhlandi. Reytingni hisoblashda faqat grant olganlar qatnashadi.

| O‘rin | OTM yoki fakultet | Grant olganlar | O‘rtacha ball |
|---:|---|---:|---:|
| 1 | Samarqand davlat chet tillar instituti, Payariq «Xorijiy tillar» fakulteti | 2 | **174,55** |
| 2 | Samarqand davlat chet tillar instituti, Narpay «Xorijiy tillar» fakulteti | 8 | 171,84 |
| 3 | Samarqand davlat chet tillar instituti | 468 | 168,84 |

**Xulosa.** Payariq fakultetida ikki nafar grant sohibining 186,10 va 163,00 ballari o‘rtacha 174,55 ballni berdi. Raqobatni baholash uchun bir o‘ringa nechta abituriyent da’vogarlik qilganini ham bilish kerak.

### 3. Iqtisodiyotda qabul qilinmagan eng yuqori ball egasi kim?

[3-so‘rov](analysis.sql#L57-L73) · Tanlangan yo‘nalish **Iqtisodiyot**. So‘rov `table-secondary` klassini qo‘shimcha CSS klasslari bilan birga ham taniydi. `NOT EXISTS` boshqa tanlovida grant yoki kontrakt olganlarni chiqarib tashlaydi.

| Abituriyent | OTM | Ta’lim tili | Ta’lim shakli | Ball |
|---|---|---|---|---:|
| A. M. R. | Farg‘ona davlat universiteti | O‘zbekcha | Kunduzgi | **196,90** |

**Xulosa.** Farg‘ona davlat universitetining kunduzgi Iqtisodiyot yo‘nalishida 196,90 ball olgan abituriyentning arxivda qabul yozuvi yo‘q. Bu natijaning o‘zi qabul qilinmaslik sababini ko‘rsatmaydi.

Ochiq jadvalda faqat bosh harflar keltirildi. SQL natijasining `F.I.SH` ustunida manbadagi familiya va initsiallar chiqadi.

### 4. O‘zbek va rus tillaridagi guruhlarda grant ulushi qanday farq qiladi?

[4-so‘rov](analysis.sql#L75-L87) · Har bir guruhdagi grant olganlar soni shu tildagi noyob abituriyentlar soniga bo‘lindi. Arxivda har bir ID faqat bitta ta’lim tilida uchraydi.

| Ta’lim tili | Abituriyentlar | Grant olganlar | Grant ulushi |
|---|---:|---:|---:|
| O‘zbekcha | 250 864 | 25 712 | **10,25%** |
| Ruscha | 29 056 | 1 469 | **5,06%** |

**Xulosa.** O‘zbek tilidagi guruhda grant olganlar ulushi rus tilidagi guruhga qaraganda **5,19 foiz punktiga yuqori**. Bu farqdan ajratilgan grant kvotalari sonini yoki ta’lim tilining mustaqil ta’sirini aniqlab bo‘lmaydi.
