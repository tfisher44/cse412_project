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
    country_code,
    crop_code,
    year,
    yield,
    area_harvested
FROM harvest_staging
ON CONFLICT (country_code, crop_code, year) DO NOTHING;