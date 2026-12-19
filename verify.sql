-- Azure SQL Query Editor yoki SSMS da yuklashdan keyin bajaring.
SELECT COUNT_BIG(*) AS total_rows,             -- 1088341
       COUNT(DISTINCT [ID]) AS unique_ids,    -- 287597
       COUNT_BIG(*) - COUNT_BIG([Ball]) AS missing_scores,  -- 0
       MIN([Ball]) AS min_score,              -- 56.7
       MAX([Ball]) AS max_score               -- 214.8
FROM dbo.abituriyent_2024;

SELECT [Status], COUNT_BIG(*) AS row_count
FROM dbo.abituriyent_2024
GROUP BY [Status]
ORDER BY [Status];
-- Grant 28655, Kontrakt 99829, Yiqilgan 959857

SELECT DATA_TYPE, NUMERIC_PRECISION
FROM INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_SCHEMA = 'dbo' AND TABLE_NAME = 'abituriyent_2024'
  AND COLUMN_NAME = 'Ball';  -- float, 53
