CREATE TABLE country (
    country_code INTEGER,
    country_name TEXT NOT NULL,
    PRIMARY KEY(country_code)
);
CREATE TABLE crop (
    crop_code INTEGER,
    crop_name TEXT NOT NULL,
    PRIMARY KEY (crop_code)
);
-- DROP TABLE ftw_cropland;
CREATE TABLE ftw_cropland (
	country_code INTEGER,
    year INTEGER,
	area DECIMAL NOT NULL,
	confidence_score DECIMAL,
	PRIMARY KEY (country_code, year),
	FOREIGN KEY (country_code) REFERENCES country
);
CREATE TABLE faostat_harvested_record (
	country_code INTEGER,
	crop_code INTEGER,
	year INTEGER,
	yield DECIMAL, 
	area_harvested DECIMAL,
	PRIMARY KEY (country_code, crop_code, year),
    FOREIGN KEY (country_code) REFERENCES country,
    FOREIGN KEY (crop_code) REFERENCES crop
);
CREATE TABLE faostat_land_use_categories (
    category_code INTEGER,
    category_name TEXT NOT NULL,
    PRIMARY KEY(category_code)
);
CREATE TABLE faostat_land_use_record (
    country_code INTEGER NOT NULL,
    category_code INTEGER NOT NULL,
    year INTEGER NOT NULL,
    area DECIMAL NOT NULL,
    PRIMARY KEY (country_code, category_code, year),
    FOREIGN KEY (country_code) REFERENCES country,
    FOREIGN KEY (category_code) REFERENCES faostat_land_use_categories
);