
CREATE TABLE faostat_records_staging (
  area_code      INTEGER,
  area_code_m49  TEXT,
  area           TEXT,
  item_code      INTEGER,
  item_code_cpc  TEXT,
  item           TEXT,
  element_code   INTEGER,
  element        TEXT,
  year_code      TEXT,
  year           INTEGER,
  unit           TEXT,
  value          DECIMAL,
  flag           TEXT,
  note           TEXT
);

\copy faostat_records_staging FROM 'Production_Crops_Livestock_E_All_Data_(Normalized)/Production_Crops_Livestock_E_All_Data_(Normalized).csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')

INSERT INTO faostat_harvested_record (country_code, crop_code, year, yield, area_harvested)
SELECT s.area_code,
       s.item_code,
       s.year,
       MAX(s.value) FILTER (WHERE s.element = 'Yield'),
       MAX(s.value) FILTER (WHERE s.element = 'Area harvested')
FROM faostat_records_staging s
JOIN country c ON c.country_code = s.area_code
JOIN crop cr ON cr.crop_code = s.item_code
WHERE s.element IN ('Yield', 'Area harvested')
  AND s.value IS NOT NULL
GROUP BY s.area_code, s.item_code, s.year
ON CONFLICT (country_code, crop_code, year) DO NOTHING;

DROP TABLE faostat_records_staging;
