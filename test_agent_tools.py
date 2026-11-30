import psycopg2
import pytest

from app.tools import MAX_ROWS, build_chart_spec, execute_sql, get_database_schema

ROWS = [{"year": 2020, "area": 1.0}, {"year": 2021, "area": 2.0}]


# ---- build_chart_spec (no database needed) --------------------------------
def test_chart_spec_valid():
    spec = build_chart_spec(ROWS, "line", "year", "area", "Trend")
    assert spec["x"] == "year" and spec["y"] == "area" and spec["data"] == ROWS


def test_chart_spec_no_rows():
    with pytest.raises(ValueError):
        build_chart_spec([], "line", "year", "area", "Trend")


def test_chart_spec_bad_type():
    with pytest.raises(ValueError):
        build_chart_spec(ROWS, "pie", "year", "area", "Trend")


def test_chart_spec_bad_column():
    with pytest.raises(ValueError):
        build_chart_spec(ROWS, "bar", "year", "nope", "Trend")


# ---- database-backed -------------------------------------------------------
def test_schema_lists_expected_tables():
    schema = get_database_schema()
    for table in ("country", "crop", "ftw_cropland", "faostat_land_use_record",
                  "faostat_land_use_categories", "faostat_harvested_record"):
        assert table in schema["tables"]
    assert schema["constraints"]


def test_row_cap_and_truncated_flag():
    result = execute_sql(f"SELECT generate_series(1, {MAX_ROWS + 5}) AS n;")
    assert result["row_count"] == MAX_ROWS
    assert result["truncated"] is True


def test_small_result_not_truncated():
    assert execute_sql("SELECT 1 AS n;")["truncated"] is False


def test_data_modifying_cte_is_blocked_by_readonly_session():
    # Passes the WITH check, so the read-only transaction must stop it.
    with pytest.raises(psycopg2.Error):
        execute_sql(
            "WITH d AS (DELETE FROM country RETURNING *) SELECT * FROM d;"
        )
