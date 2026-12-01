import os

import psycopg2
import sqlparse
from dotenv import load_dotenv
from psycopg2.extras import RealDictCursor
import pandas as pd
import plotly.express as px

load_dotenv(".env.local")

MAX_ROWS = 200  # NEW: cap rows sent back to the LLM

# handles database integration
def get_db_connection():
    """Create and return a PostgreSQL database connection."""

    required_variables = [
        "DB_NAME",
        "DB_USER",
        "DB_HOST",
        "DB_PORT",
    ]

    missing_variables = [
        variable
        for variable in required_variables
        if not os.getenv(variable)
    ]

    if missing_variables:
        raise RuntimeError(
            "Missing environment variables: "
            + ", ".join(missing_variables)
        )

    connection_settings = {
        "dbname": os.getenv("DB_NAME"),
        "user": os.getenv("DB_USER"),
        "host": os.getenv("DB_HOST"),
        "port": int(os.getenv("DB_PORT")),
    }

    password = os.getenv("DB_PASSWORD")

    if password:
        connection_settings["password"] = password

    return psycopg2.connect(**connection_settings)

# prevents empty, multiple, and write queries
def validate_read_only_query(query):
    """Validate that the input contains one read-only query."""

    if not query or not query.strip():
        raise ValueError("The SQL query cannot be empty.")

    statements = [
        statement
        for statement in sqlparse.split(query)
        if statement.strip()
    ]

    if len(statements) != 1:
        raise ValueError(
            "Only one SQL statement can be executed at a time."
        )

    normalized_query = statements[0].strip().upper()

    if not normalized_query.startswith(("SELECT", "WITH")):
        raise ValueError(
            "Only SELECT and WITH queries are permitted."
        )

    return statements[0]

# executes read-only queries
def execute_sql(query):
    """
    Execute one read-only SQL query.

    Returns:
        A dictionary containing columns, rows, row count, and whether
        the rows were truncated to MAX_ROWS.
    """

    validated_query = validate_read_only_query(query)
    connection = None

    try:
        connection = get_db_connection()
        connection.set_session(readonly=True, autocommit=False)

        with connection.cursor(
            cursor_factory=RealDictCursor
        ) as cursor:
            cursor.execute(
                "SET LOCAL statement_timeout = 10000;"
            )
            cursor.execute(validated_query)

            # CHANGED: fetchmany instead of fetchall so huge results
            # can't flood the LLM context
            fetched = cursor.fetchmany(MAX_ROWS + 1)
            rows = [dict(row) for row in fetched[:MAX_ROWS]]

            columns = [
                description.name
                for description in cursor.description
            ]

        connection.commit()

        return {
            "columns": columns,
            "rows": rows,
            "row_count": len(rows),
            "truncated": len(fetched) > MAX_ROWS,
        }

    except Exception:
        if connection is not None:
            connection.rollback()

        raise

    finally:
        if connection is not None:
            connection.close()


# get_database_schema()
def get_database_schema():
    """
    Retrieves column information, primary keys, and
    foreign keys for the main agricultural tables.
    """

    query = """
        SELECT
            table_name,
            column_name,
            data_type,
            is_nullable
        FROM information_schema.columns
        WHERE table_schema = 'public'
        AND table_name IN (
            'country',
            'crop',
            'faostat_harvested_record',
            'faostat_land_use_categories',
            'faostat_land_use_record',
            'ftw_cropland'
        )
        ORDER BY table_name, ordinal_position;
    """

    result = execute_sql(query)
    schema = {}

    for row in result["rows"]:
        table_name = row["table_name"]

        if table_name not in schema:
            schema[table_name] = {
                "columns": [],
                "primary_keys": [],
                "foreign_keys": []
            }

        schema[table_name]["columns"].append({
            "column_name": row["column_name"],
            "data_type": row["data_type"],
            "is_nullable": row["is_nullable"]
        })

    primary_key_query = """
        SELECT
            tc.table_name,
            kcu.column_name
        FROM information_schema.table_constraints AS tc
        JOIN information_schema.key_column_usage AS kcu
            ON tc.constraint_catalog = kcu.constraint_catalog
            AND tc.constraint_schema = kcu.constraint_schema
            AND tc.constraint_name = kcu.constraint_name
            AND tc.table_name = kcu.table_name
            AND tc.table_schema = kcu.table_schema
        WHERE tc.constraint_type = 'PRIMARY KEY'
        AND tc.table_schema = 'public'
        ORDER BY tc.table_name, kcu.ordinal_position;
    """

    primary_keys = execute_sql(primary_key_query)

    for row in primary_keys["rows"]:
        table_name = row["table_name"]

        if table_name in schema:
            schema[table_name]["primary_keys"].append(
                row["column_name"]
            )

    foreign_key_query = """
        SELECT
            tc.table_name,
            kcu.column_name,
            ref.table_name AS referenced_table,
            ref.column_name AS referenced_column
        FROM information_schema.table_constraints AS tc
        JOIN information_schema.key_column_usage AS kcu
            ON tc.constraint_catalog = kcu.constraint_catalog
            AND tc.constraint_schema = kcu.constraint_schema
            AND tc.constraint_name = kcu.constraint_name
            AND tc.table_name = kcu.table_name
            AND tc.table_schema = kcu.table_schema
        JOIN information_schema.referential_constraints AS rc
            ON tc.constraint_catalog = rc.constraint_catalog
            AND tc.constraint_schema = rc.constraint_schema
            AND tc.constraint_name = rc.constraint_name
        JOIN information_schema.key_column_usage AS ref
            ON rc.unique_constraint_catalog = ref.constraint_catalog
            AND rc.unique_constraint_schema = ref.constraint_schema
            AND rc.unique_constraint_name = ref.constraint_name
            AND kcu.position_in_unique_constraint = ref.ordinal_position
        WHERE tc.constraint_type = 'FOREIGN KEY'
        AND tc.table_schema = 'public'
        ORDER BY tc.table_name, kcu.ordinal_position;
    """

    foreign_keys = execute_sql(foreign_key_query)

    for row in foreign_keys["rows"]:
        table_name = row["table_name"]

        if table_name in schema:
            schema[table_name]["foreign_keys"].append({
                "column_name": row["column_name"],
                "referenced_table": row["referenced_table"],
                "referenced_column": row["referenced_column"]
            })

    return schema


# visualize_result(result)
def visualize_result(result):  # generates charts from SQL query results
    """
    Generates a visualization based on SQL query results.
    Returns a Plotly figure or None.
    """

    if not result or not result.get("rows"):
        return None

    df = pd.DataFrame(
        result["rows"],
        columns=result["columns"]
    )

    if len(df) < 2:
        return None

    # Converts PostgreSQL into numeric values
    for column in df.columns:
        converted = pd.to_numeric(
            df[column], errors="coerce"
        )

        if (
            df[column].notna().any()
            and converted.notna().sum()
            == df[column].notna().sum()
        ):
            df[column] = converted

    # Identifies numeric measurement columns
    numeric_columns = [
        column
        for column in df.select_dtypes(include="number").columns
        if column.lower() != "year"
        and not column.lower().endswith("_code")
        and not column.lower().endswith("_id")
    ]

    if not numeric_columns:
        return None

    # Line charts for trends over time
    if "year" in df.columns:
        if df["year"].duplicated().any():
            return None

        df = df.sort_values("year")

        return px.line(
            df,
            x="year",
            y=numeric_columns[0],
            markers=True,
            title="Results Over Time"
        )

    # Identifies categorical columns
    categorical_columns = [
        column
        for column in df.select_dtypes(
            include=["object", "string", "category"]
        ).columns
    ]

    # Bar chart for comparisons
    if categorical_columns:
        category = categorical_columns[0]

        if df[category].duplicated().any():
            return None

        return px.bar(
            df,
            x=category,
            y=numeric_columns[0],
            title="Query Results Comparison"
        )

    return None
