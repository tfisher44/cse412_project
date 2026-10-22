CREATE TABLE faostat_food_and_agriculture (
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

\copy faostat_food_and_agriculture FROM 'Production_Crops_Livestock_E_All_Data_(Normalized)/Production_Crops_Livestock_E_All_Data_(Normalized).csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')

INSERT INTO country (country_code, country_name)
SELECT DISTINCT area_code, area
FROM faostat_food_and_agriculture
WHERE area_code < 5000
ON CONFLICT (country_code) DO NOTHING;

INSERT INTO crop (crop_code, crop_name)
SELECT DISTINCT item_code, item
FROM faostat_food_and_agriculture
WHERE element = 'Area harvested'
  AND item_code < 1700
ON CONFLICT (crop_code) DO NOTHING;

DROP TABLE faostat_food_and_agriculture;
