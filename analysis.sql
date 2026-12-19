-- 2-topshiriq. Azure SQL / SQL Server. To‘rtta so‘rov faqat ma’lumot o‘qiydi.

-- 1. Har bir abituriyentning eng yaxshi natijasi.
-- 2 = Grant, 1 = Kontrakt, 0 = birorta tanlovda ham qabul qilinmagan.
;WITH Abituriyent AS (
    SELECT [ID],
           MAX(CASE [Status] WHEN N'Grant' THEN 2
                             WHEN N'Kontrakt' THEN 1 ELSE 0 END) AS daraja
    FROM dbo.abituriyent_2024
    GROUP BY [ID]
),
Taqsimot AS (
    SELECT daraja, COUNT_BIG(*) AS soni, SUM(COUNT_BIG(*)) OVER () AS jami
    FROM Abituriyent
    GROUP BY daraja
),
-- 100,00% = 10 000 birlik. Bo‘lishdan ortgan birliklar eng katta
-- qoldiqlarga beriladi, shunda ko‘rsatilgan ulushlar yig‘indisi 100,00% bo‘ladi.
Ulush AS (
    SELECT daraja, soni, soni * 10000 / jami AS birlik, soni * 10000 % jami AS qoldiq
    FROM Taqsimot
),
Tartib AS (
    SELECT daraja, soni, birlik,
           10000 - SUM(birlik) OVER () AS ortgan,
           ROW_NUMBER() OVER (ORDER BY qoldiq DESC, daraja DESC) AS navbat
    FROM Ulush
)
SELECT CASE daraja WHEN 2 THEN N'Grant' WHEN 1 THEN N'Kontrakt'
                   ELSE N'Yiqilgan' END AS [Status],
       soni AS abituriyentlar,
       CAST((birlik + CASE WHEN navbat <= ortgan THEN 1 ELSE 0 END)
            / 100.0 AS decimal(5,2)) AS ulush_foiz
FROM Tartib
ORDER BY daraja DESC;

-- 2. Grant olganlarning o‘rtacha bali bo‘yicha dastlabki uch o‘rin.
-- OTM nomlari manbadagidek, reyting yaxlitlashdan oldin hisoblanadi.
;WITH Grantlar AS (
    SELECT [Oliy ta'lim muassasasi] AS otm,
           COUNT(DISTINCT [ID]) AS grant_olganlar,
           AVG(CAST([Ball] AS decimal(9,2))) AS ortacha
    FROM dbo.abituriyent_2024
    WHERE [Status] = N'Grant'
    GROUP BY [Oliy ta'lim muassasasi]
),
Reyting AS (
    SELECT DENSE_RANK() OVER (ORDER BY ortacha DESC) AS orin,
           otm, grant_olganlar, ortacha
    FROM Grantlar
)
SELECT orin, otm, grant_olganlar, CAST(ortacha AS decimal(9,2)) AS ortacha_ball
FROM Reyting
WHERE orin <= 3
ORDER BY orin, otm;

-- 3. Iqtisodiyot. Boshqa tanlovda qabul qilingan ID lar chiqarib tashlanadi.
-- Eng yuqori ball teng bo‘lsa, barcha mos yozuvlar qaytadi.
DECLARE @Yonalish nvarchar(200) = N'Iqtisodiyot';

SELECT TOP (1) WITH TIES
       a.[F.I.SH], CAST(a.[Ball] AS decimal(9,2)) AS ball,
       a.[Yo'nalish], a.[Oliy ta'lim muassasasi] AS otm,
       a.[Ta'lim tili], a.[Ta'lim shakli], a.[TR class]
FROM dbo.abituriyent_2024 AS a
WHERE a.[Yo'nalish] = @Yonalish
  AND N' ' + a.[TR class] + N' ' LIKE N'% table-secondary %'
  AND NOT EXISTS (
      SELECT 1
      FROM dbo.abituriyent_2024 AS b
      WHERE b.[ID] = a.[ID] AND b.[Status] IN (N'Grant', N'Kontrakt')
  )
ORDER BY a.[Ball] DESC;

-- 4. Har bir til guruhida grant olgan abituriyentlar ulushi.
;WITH TilNatija AS (
    SELECT [Ta'lim tili] AS til, [ID],
           MAX(CASE WHEN [Status] = N'Grant' THEN 1 ELSE 0 END) AS grant_olgan
    FROM dbo.abituriyent_2024
    WHERE [Ta'lim tili] IN (N'O''zbekcha', N'Русский')
    GROUP BY [Ta'lim tili], [ID]
)
SELECT til, COUNT(*) AS abituriyentlar, SUM(grant_olgan) AS grant_olganlar,
       CAST(100.0 * SUM(grant_olgan) / COUNT(*) AS decimal(5,2)) AS grant_foiz
FROM TilNatija
GROUP BY til
ORDER BY grant_foiz DESC, til;
