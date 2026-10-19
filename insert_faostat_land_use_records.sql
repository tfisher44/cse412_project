CREATE TABLE faostat_records_staging (
  area_code      INTEGER,
  area_code_m49  TEXT,
  area           TEXT,
  item_code      INTEGER,
  item           TEXT,
  element_code   INTEGER,
  element        TEXT,
  year_code      TEXT,
  year           INTEGER,
  unit           TEXT,
  value          DECIMAL,
  flag           TEXT,
  notes          TEXT
);

-- NOTE: you need to add your file path before the csv file
COPY faostat_records_staging (area_code, area_code_m49, area, item_code, item, element_code, element, year_code, year, unit, value, flag, notes)
FROM 'FAOSTAT_LandUse_All_Data_Normalized.csv'
WITH (FORMAT csv, HEADER true);

-- delete later. needed to fill this table first due to the foreign key
INSERT INTO country (country_code, country_name)
SELECT DISTINCT area_code, area
FROM faostat_records_staging
WHERE area_code < 5000;

INSERT INTO faostat_land_use_record (country_code, category_code, year, area)
SELECT area_code, item_code, year, value * 1000
FROM faostat_records_staging
WHERE element = 'Area'
AND area_code < 5000
AND value IS NOT NULL;