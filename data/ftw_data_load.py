import duckdb
import pycountry

con = duckdb.connect()
con.execute("INSTALL httpfs; LOAD httpfs;")
con.execute("SET s3_endpoint='data.source.coop';")
con.execute("SET s3_url_style='path';")
con.execute("SET TimeZone='UTC';")
base = "s3://ftw/global-data/predictions/vectors/alpha/results-by-admin-conf"

# load the data
ftw_df = con.execute(f"""
SELECT
    "admin:country_code" AS country_iso2,
    EXTRACT(year FROM "determination:datetime") AS year,
    SUM("metrics:area") / 10000.0 AS area,
    SUM(confidence * "metrics:area") / SUM("metrics:area") AS confidence_score
FROM read_parquet('{base}/**/*.parquet', hive_partitioning=true)
GROUP BY country_iso2, year
""").df()

# convert the iso2 codes to m49 codes and add to the df
def iso2_to_m49(code):
    country = pycountry.countries.get(alpha_2=code)
    return country.numeric if country else None

ftw_df["m49"] = ftw_df["country_iso2"].map(iso2_to_m49)

# FTW codes with no ISO match
print(ftw_df[ftw_df.m49.isna()])

# save the dataset as a csv
ftw_df.to_csv("ftw_yearly_data_temp.csv", index=False)