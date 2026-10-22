CREATE TABLE harvest_staging (
    country_code INTEGER,
    crop_code INTEGER,
    year INTEGER,
    yield DECIMAL,
    area_harvested DECIMAL
);

CREATE TABLE IF NOT EXISTS harvest_staging (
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
    m.faostat_code,
    h.crop_code,
    h.year,
    h.yield,
    h.area_harvested
FROM harvest_staging h
JOIN country_code_mapping m
    ON h.country_code = m.m49_code
JOIN country c
    ON m.faostat_code = c.country_code
JOIN crop cr
    ON h.crop_code = cr.crop_code
ON CONFLICT (country_code, crop_code, year) DO NOTHING;
