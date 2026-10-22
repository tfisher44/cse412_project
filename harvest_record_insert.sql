CREATE TABLE harvest_staging (
    country_code INTEGER,
    crop_code INTEGER,
    year INTEGER,
    yield DECIMAL,
    area_harvested DECIMAL
);

-- NOTE: you need to add your file path before the csv file
COPY harvest_staging (country_code, crop_code, year, yield, area_harvested)
WITH (FORMAT csv, HEADER true);

-- delete later. needed to fill this table first due to the foreign key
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

-- drop temporary table
DROP TABLE harvest_staging;
