"""Gemini integration: chat session + automatic function calling over app/tools.py."""
import datetime
import decimal
import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

try:  # works as part of the app/ package or when run from inside app/
    from app import tools
except ImportError:
    import tools

load_dotenv(".env.local")

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
MAX_TOOL_CALLS = 8  # per user question

SYSTEM_PROMPT = """You are a data assistant for agricultural land-use data. You answer questions by querying a
PostgreSQL database with your tools, then explaining the results in plain language.

Tables: country(country_code, country_name); crop(crop_code, crop_name);
ftw_cropland(country_code, year, area, confidence_score)  -- satellite-derived (Fields of the World);
faostat_land_use_record(country_code, category_code, year, area);
faostat_land_use_categories(category_code, category_name);
faostat_harvested_record(country_code, crop_code, year, yield, area_harvested).

Facts:
- All land-use areas are in hectares (FAOSTAT 1000 ha values were converted).
- Cropland is category_code 6620; total country area is 6600.
- Country names follow FAOSTAT, e.g. 'United States of America'. Crop names look like 'Almonds, in shell'.
- Compare FTW vs FAOSTAT by joining on country_code and year. Data goes up to 2024.

Rules:
- Call get_database_schema if you are unsure of a column. Only SELECT queries are permitted; you cannot modify data.
- If a query errors, read the error, fix the query, and retry.
- If a name returns no rows, try ILIKE with wildcards to find the right spelling. If a query returns no rows, say so clearly.
- visualize_result takes no arguments: it charts your most recent execute_sql result. Use it for trends over
  time or rankings. For a good chart, select only the columns to plot: 'year' plus ONE numeric measure for a
  trend, or ONE name column plus ONE numeric measure for a comparison. Year or name values must be unique.
- Report numbers faithfully from query results; never invent data. State units. Mention when results are truncated.
"""


def _jsonable(value):
    if isinstance(value, decimal.Decimal):
        return float(value)
    if isinstance(value, (datetime.date, datetime.datetime)):
        return value.isoformat()
    return value


class GeminiAgent:
    def __init__(self):
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError(
                "Missing GEMINI_API_KEY. Copy .env.example to .env.local and fill it in."
            )

        self.client = genai.Client(
            api_key=api_key, http_options=types.HttpOptions(timeout=60_000)
        )
        self._last_result: dict | None = None
        self._queries: list[str] = []
        self._figures: list = []

        self.chat = self.client.chats.create(
            model=GEMINI_MODEL,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                tools=self._build_tools(),
                temperature=0,
                automatic_function_calling=types.AutomaticFunctionCallingConfig(
                    maximum_remote_calls=MAX_TOOL_CALLS
                ),
            ),
        )

    def _build_tools(self):
        """Wrap tools.py functions so errors go back to the model and state stays per-agent."""

        def get_database_schema() -> dict:
            """Get the database schema: tables, columns, types, primary keys and foreign keys."""
            try:
                return tools.get_database_schema()
            except Exception as e:
                return {"error": str(e)}

        def execute_sql(query: str) -> dict:
            """Execute ONE read-only PostgreSQL SELECT query and return rows or an error message.

            Args:
                query: A single SELECT (or WITH ... SELECT) statement.
            """
            try:
                result = tools.execute_sql(query)
            except Exception as e:
                return {"error": str(e)}  # model reads this and fixes its query
            rows = [{k: _jsonable(v) for k, v in r.items()} for r in result["rows"]]
            self._last_result = {**result, "rows": rows}
            self._queries.append(query.strip())
            return self._last_result

        def visualize_result() -> dict:
            """Create a chart from the most recent execute_sql result (no arguments).

            Works for trends over time (a unique 'year' column plus a numeric column) and for
            comparisons (a unique name column plus a numeric column). Call it right after execute_sql.
            """
            if not self._last_result:
                return {"error": "No query result to chart. Call execute_sql first."}
            try:
                figure = tools.visualize_result(self._last_result)
            except Exception as e:
                return {"error": str(e)}
            if figure is None:
                return {
                    "status": "No chart could be made (needs 2+ rows, a numeric column, and unique "
                    "year or name values). Explain the results in text instead."
                }
            self._figures.append(figure)
            return {"status": "Chart will be displayed to the user."}

        return [get_database_schema, execute_sql, visualize_result]

    def ask(self, question: str) -> dict:
        """Send a question. Returns {"text", "figures", "queries", "error"}."""
        error = None
        for attempt in range(1, 4):  # up to 3 tries on temporary Gemini errors
            self._queries, self._figures, self._last_result = [], [], None
            try:
                response = self.chat.send_message(question)
                text = response.text or "I couldn't produce an answer. Try rephrasing the question."
                error = None
                break
            except errors.APIError as e:
                error = f"{e.code}: {e.message}"
                if e.code in (500, 503, 504) and attempt < 3:
                    time.sleep(3 * attempt)  # wait 3s, then 6s
                    continue
                text = (
                    "The Gemini rate limit was hit. Please wait a minute and try again."
                    if e.code == 429
                    else "Gemini is busy or returned an error. Please try again shortly."
                )
                break
            except Exception as e:  # timeouts, network problems
                error = f"{type(e).__name__}: {e}"
                text = "Could not reach Gemini (timeout or network issue). Please try again."
                break
        return {"text": text, "figures": self._figures, "queries": self._queries, "error": error}


if __name__ == "__main__":  # smoke test: python app/agent.py
    agent = GeminiAgent()
    while question := input("\nAsk> ").strip():
        out = agent.ask(question)
        print("\nSQL:", *out["queries"], sep="\n  ")
        print("\n" + out["text"])
        if out["figures"]:
            print(f"[{len(out['figures'])} chart(s) generated - view them in the Streamlit app]")
        if out["error"]:
            print("DEBUG:", out["error"])
