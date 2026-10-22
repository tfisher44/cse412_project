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