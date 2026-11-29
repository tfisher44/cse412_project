from app.tools import get_database_schema
import pandas as pd
import plotly.express as px

def test_get_database_schema():
    schema = get_database_schema()

    expected_tables = {
        "country",
        "crop",
        "faostat_harvested_record",
        "faostat_land_use_categories",
        "faostat_land_use_record",
        "ftw_cropland"
    }

    assert isinstance(schema, dict)
    assert set(schema.keys()) == expected_tables


def test_column_information():
    schema = get_database_schema()

    columns = schema["country"]["columns"]

    column_names = [
        column["column_name"]
        for column in columns
    ]

    assert "country_code" in column_names
    assert "country_name" in column_names


def test_primary_keys():
    schema = get_database_schema()

    assert schema["country"]["primary_keys"] == [
        "country_code"
    ]

    assert set(
        schema["faostat_harvested_record"]["primary_keys"]
    ) == {
        "country_code",
        "crop_code",
        "year"
    }


def test_foreign_keys():
    schema = get_database_schema()

    foreign_keys = schema[
        "faostat_harvested_record"
    ]["foreign_keys"]

    assert {
        "column_name": "country_code",
        "referenced_table": "country",
        "referenced_column": "country_code"
    } in foreign_keys

    assert {
        "column_name": "crop_code",
        "referenced_table": "crop",
        "referenced_column": "crop_code"
    } in foreign_keys
