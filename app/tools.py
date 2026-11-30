import os

import psycopg2
import sqlparse
from dotenv import load_dotenv
from psycopg2.extras import RealDictCursor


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
