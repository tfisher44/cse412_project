-- Copy the data into a staging table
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
FROM 'data/FAOSTAT_LandUse_All_Data_Normalized.csv'
WITH (FORMAT csv, HEADER true);

INSERT INTO country (country_code, country_name)
SELECT DISTINCT area_code, area
FROM faostat_records_staging
WHERE area_code < 5000
ON CONFLICT (country_code) DO NOTHING;

-- loading the land use categories data
INSERT INTO faostat_land_use_categories
    (category_code, category_name)
VALUES 
    (6610, 'Agricultural land');
    (66710, 'Agricultural practices');
    (6602, 'Agriculture');
    (6611, 'Agriculture area actually irrigated');
    (6672, 'Agriculture area certified organic');
    (6671, 'Agriculture area under organic agric.');
    (67620, 'Aquaculture and Fisheries');
    (6621, 'Arable land');
    (6773, 'Coastal waters');
    (6641, 'Coastal waters used for aquac. or holding facilities');
    (6642, 'Coastal waters used for capture fisheries');
    (6600, 'Country area');
    (6620, 'Cropland');
    (6694, 'Cropland area actually irrigated');
    (6669, 'Cropland area certified organic');
    (6665, 'Cropland area under conservation tillage');
    (6664, 'Cropland area under conventional tillage');
    (6668, 'Cropland area under organic agric.');
    (6774, 'Cropland area under protective cover');
    (6666, 'Cropland area under zero or no tillage');
    (6644, 'EEZ used for aquac. or holding facilities');
    (6645, 'EEZ used for capture fisheries');
    (6643, 'Exclusive Economic Zone (EEZ)');
    (6649, 'Farm buildings and Farmyards');
    (6646, 'Forest land');
    (66630, 'Forestland');
    (6695, 'Forestry area actually irrigated');
    (6680, 'Inland waters');
    (6767, 'Inland waters used for aquac. or holding facilities');
    (6771, 'Inland waters used for capture fisheries');
    (66900, 'Irrigation');
    (6601, 'Land area');
    (6616, 'Land area actually irrigated');
    (6690, 'Land area equipped for irrigation');
    (6762, 'Land used for aquaculture');
    (6717, 'Naturally regenerating forest');
    (6670, 'Other land');
    (6656, 'Perm. meadows & pastures - Cultivated');
    (6659, 'Perm. meadows & pastures - Nat. growing');
    (6657, 'Perm. meadows & pastures area actually irrig.');
    (6682, 'Perm. meadows & pastures area certified organic');
    (6681, 'Perm. meadows & pastures area under organic agric.');
    (6650, 'Permanent crops');
    (6655, 'Permanent meadows and pastures');
    (6716, 'Planted Forest');
    (6714, 'Primary Forest');
    (6630, 'Temporary crops');
    (6640, 'Temporary fallow');
    (6633, 'Temporary meadows and pastures');
    (66800, 'Water');

-- fill in the FAOSTAT land use record table
INSERT INTO faostat_land_use_record (country_code, category_code, year, area)
SELECT area_code, item_code, year, value * 1000
FROM faostat_records_staging
WHERE element = 'Area'
AND area_code < 5000
AND value IS NOT NULL;

-- fill in the data for the crop dataset
CREATE TABLE harvest_source_staging (
    area_code INTEGER,
    area_code_m49 TEXT,
    area TEXT,
    item_code INTEGER,
    item_code_cpc TEXT,
    item TEXT,
    element_code INTEGER,
    element TEXT,
    year_code TEXT,
    year INTEGER,
    unit TEXT,
    value DECIMAL,
    flag TEXT,
    note TEXT
);

COPY harvest_source_staging (
    area_code, area_code_m49, area, item_code,
    item_code_cpc, item, element_code, element,
    year_code, year, unit, value, flag, note
)
FROM 'data/Production_Crops_Livestock_E_All_Data_(Normalized).csv'
WITH (FORMAT csv, HEADER true);

INSERT INTO crop (crop_code, crop_name)
SELECT DISTINCT ON (item_code)
    item_code,
    item
FROM harvest_source_staging
WHERE element IN ('Yield', 'Area harvested')
  AND item_code IS NOT NULL
  AND item IS NOT NULL
ORDER BY item_code, item
ON CONFLICT (crop_code) DO NOTHING;

CREATE TABLE harvest_staging (
    country_code INTEGER,
    crop_code INTEGER,
    year INTEGER,
    yield DECIMAL,
    area_harvested DECIMAL
);

-- NOTE: you need to add your file path before the csv file
COPY harvest_staging (country_code, crop_code, year, yield, area_harvested)
FROM 'data/harvest_record.csv'
WITH (FORMAT csv, HEADER true);

-- fill in the faostat harvested table
INSERT INTO faostat_harvested_record (country_code, crop_code, year, yield, area_harvested)
SELECT
    faostat.area_code,
    harvest_staging.crop_code,
    harvest_staging.year,
    harvest_staging.yield,
    harvest_staging.area_harvested
FROM harvest_staging
JOIN (
    SELECT DISTINCT area_code, REPLACE(area_code_m49, '''', '') AS area_code_m49
    FROM faostat_records_staging
    WHERE area_code < 5000
) faostat ON faostat.area_code_m49 = harvest_staging.country_code::TEXT
JOIN crop ON crop.crop_code = harvest_staging.crop_code
ON CONFLICT (country_code, crop_code, year) DO NOTHING;

-- fill in the FTW cropland table
CREATE TABLE ftw_staging (
    country_iso2 CHAR(2),
    year INTEGER,
    area DECIMAL,
    confidence_score DECIMAL,
    m49_code TEXT
);

-- NOTE: you need to add your file path before the csv file
COPY ftw_staging (country_iso2, year, area, confidence_score, m49_code)
FROM 'data/ftw_yearly_data_temp.csv'
WITH (FORMAT csv, HEADER true);

-- insert staging data into ftw_cropland table, converting m49_code to faostat country code
INSERT INTO ftw_cropland (country_code, year, area, confidence_score)
SELECT faostat.area_code, ftw.year, ftw.area, ftw.confidence_score
FROM ftw_staging ftw
JOIN (
    SELECT DISTINCT area_code, REPLACE(area_code_m49, '''', '') AS area_code_m49
    FROM faostat_records_staging
    WHERE area_code < 5000
) faostat ON faostat.area_code_m49 = ftw.m49_code;

-- drop temporary tables
DROP TABLE faostat_records_staging;
DROP TABLE ftw_staging;
DROP TABLE harvest_staging;
DROP TABLE harvest_source_staging;