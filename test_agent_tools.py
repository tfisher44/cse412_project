import psycopg2
import pytest

from app.tools import MAX_ROWS, execute_sql, get_database_schema


def test_schema_lists_expected_tables():
    schema = get_database_schema()
    for table in ("country", "crop", "ftw_cropland", "faostat_land_use_record",
                  "faostat_land_use_categories", "faostat_harvested_record"):
        assert table in schema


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
