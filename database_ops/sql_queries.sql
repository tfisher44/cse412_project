--  Select Queries

-- Summarize the top ten countries where satellite-derived cropland estimates are closest to FAOSTAT values.
SELECT country.country_name, ABS(ftw.area - faostat.area) AS area_diff, ROUND(100 * ABS(ftw.area - faostat.area) / faostat.area, 1) AS percent_diff
FROM ftw_cropland ftw
JOIN faostat_land_use_record faostat ON ftw.country_code = faostat.country_code
JOIN country ON country.country_code = ftw.country_code
JOIN faostat_land_use_categories faostat_cats ON faostat.category_code = faostat_cats.category_code
WHERE faostat_cats.category_name = 'Cropland'
AND faostat.year = 2024
AND ftw.year = 2024
ORDER BY percent_diff ASC
LIMIT 10;

-- Which countries have the largest difference between FTW cropland estimates and FAOSTAT cropland statistics?
SELECT country.country_name, ABS(ftw.area - faostat.area) AS area_diff, ROUND(100 * ABS(ftw.area - faostat.area) / faostat.area, 1) AS percent_diff
FROM ftw_cropland ftw
JOIN faostat_land_use_record faostat ON ftw.country_code = faostat.country_code
JOIN country ON country.country_code = ftw.country_code
JOIN faostat_land_use_categories faostat_cats ON faostat.category_code = faostat_cats.category_code
WHERE faostat_cats.category_name = 'Cropland'
AND faostat.year = 2024
AND ftw.year = 2024
ORDER BY percent_diff DESC
LIMIT 10;

-- How has the total cropland area in Argentina changed over the last 5 years?
SELECT
    c.country_name,
    l.year,
    SUM(l.area) AS total_cropland_area
FROM faostat_land_use_record AS l
JOIN country AS c
	ON l.country_code = c.country_code
WHERE c.country_name = 'Argentina'
	AND l.category_code = 6620
	AND l.year BETWEEN 2020 AND 2024
GROUP BY c.country_name, l.year
ORDER BY l.year ASC;

-- How has the yield of almonds in the United States changed over the last 10 years?
SELECT
c.country_name,
cr.crop_name,
h.year,
h.yield
FROM faostat_harvested_record AS h
JOIN country AS c
            ON h.country_code = c.country_code
JOIN crop AS cr
            ON h.crop_code = cr.crop_code
WHERE c.country_name = 'United States of America'
            AND cr.crop_name = 'Almonds, in shell'
            AND h.year BETWEEN 2015 AND 2024
ORDER BY h.year ASC;

-- How has the percentage of cropland compared to other land use types changed over the last 5 years in the United States?
SELECT
	c.country_name,
	l.year,
	ROUND(100.0 * l.area / NULLIF(t.area, 0), 2) AS cropland_percentage
FROM faostat_land_use_record AS l
JOIN country AS c
	ON l.country_code = c.country_code
JOIN faostat_land_use_record AS t
	ON l.country_code = t.country_code
	AND l.year = t.year
WHERE c.country_name = 'United States of America'
	AND l.category_code = 6620
	AND t.category_code = 6600
	AND l.year BETWEEN 2020 and 2024
ORDER BY l.year;

-- Could you show me the total cropland area in the United States in 2024?
SELECT
    c.country_name,
    l.year,
    l.area AS cropland_area
FROM faostat_land_use_record AS l
JOIN country AS c
    ON l.country_code = c.country_code
WHERE c.country_name = 'United States of America'
  AND l.category_code = 6620
  AND l.year = 2024;

-- Update: This updates the 2024 U.S. cropland area measurement.

-- This select will check the existing measurement value.
SELECT *
FROM faostat_land_use_record
WHERE country_code = 231
  AND category_code = 6620
  AND year = 2024;

-- This will update the value to a new one.
UPDATE faostat_land_use_record
SET area = 157736800.00
WHERE country_code = 231
  AND category_code = 6620
  AND year = 2024;

-- This select will verify the new measurement value.
SELECT *
FROM faostat_land_use_record
WHERE country_code = 231
  AND category_code = 6620
  AND year = 2024;

-- This will update the value to the original measurement value.
UPDATE faostat_land_use_record
SET area = 154734130.00
WHERE country_code = 231
  AND category_code = 6620
  AND year = 2024;

-- Insert: This will add a new land-use measurement for Argentina’s 2025 cropland area

--Check the record doesn’t already exist
SELECT *
FROM faostat_land_use_record
WHERE country_code = (SELECT country_code FROM country WHERE country_name = 'Argentina')
	AND category_code = 6620
	AND year = 2025;

--Insert the new measurement
INSERT INTO faostat_land_use_record (country_code, category_code, year, area)
SELECT c.country_code, 6620, 2025, 39500000.00
FROM country c
WHERE c.country_name = 'Argentina';

--Verify
SELECT c.country_name, l.year, l.area AS cropland_area
FROM faostat_land_use_record l
JOIN country c ON c.country_code = l.country_code
WHERE c.country_name = 'Argentina'
	AND l.category_code = 6620
	AND l.year = 2025;


-- Delete: This will delete a land-use measurement for Argentina’s 2025 cropland area

--Check what will be deleted
SELECT *
FROM faostat_land_use_record
WHERE country_code = (SELECT country_code FROM country WHERE country_name = 'Argentina')
AND category_code = 6620
AND year = 2025;

--Delete the record
DELETE FROM faostat_land_use_record
WHERE country_code = (SELECT country_code FROM country WHERE country_name = 'Argentina')
AND category_code = 6620
AND year = 2025;

--Verify deletion
SELECT *
FROM faostat_land_use_record
WHERE country_code = (SELECT country_code FROM country WHERE country_name = 'Argentina')
AND category_code = 6620
AND year = 2025;