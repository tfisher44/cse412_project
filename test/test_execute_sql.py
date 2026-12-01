import pytest

from app.tools import execute_sql, get_db_connection


def test_database_connection():
    connection = get_db_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT current_database(), current_user;"
            )
            result = cursor.fetchone()

        assert result is not None

    finally:
        connection.close()


def test_simple_select():
    result = execute_sql("SELECT 1 AS test_value;")

    assert result["columns"] == ["test_value"]
    assert result["row_count"] == 1
    assert result["rows"][0]["test_value"] == 1


def test_country_query():
    result = execute_sql(
        """
        SELECT country_code, country_name
        FROM country
        ORDER BY country_name
        LIMIT 5;
        """
    )

    assert "country_code" in result["columns"]
    assert "country_name" in result["columns"]
    assert result["row_count"] <= 5


def test_with_query():
    result = execute_sql(
        """
        WITH sample_data AS (
            SELECT 1 AS test_value
        )
        SELECT test_value
        FROM sample_data;
        """
    )

    assert result["row_count"] == 1
    assert result["rows"][0]["test_value"] == 1


def test_update_is_blocked():
    with pytest.raises(ValueError):
        execute_sql(
            """
            UPDATE country
            SET country_name = 'Invalid test';
            """
        )


def test_delete_is_blocked():
    with pytest.raises(ValueError):
        execute_sql(
            """
            DELETE FROM country;
            """
        )


def test_multiple_statements_are_blocked():
    with pytest.raises(ValueError):
        execute_sql(
            """
            SELECT * FROM country;
            DELETE FROM country;
            """
        )


def test_empty_query_is_blocked():
    with pytest.raises(ValueError):
        execute_sql("")
