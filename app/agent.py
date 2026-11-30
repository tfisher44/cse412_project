"""Gemini integration: chat session + automatic function calling over app/tools.py."""
import datetime
import decimal
import os
import re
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
ftw_cropland(country_code, year, area, confidence_score)  -- satellite-derived (Fields of the World, "FTW");
faostat_land_use_record(country_code, category_code, year, area)  -- official FAOSTAT statistics;
faostat_land_use_categories(category_code, category_name);
faostat_harvested_record(country_code, crop_code, year, yield, area_harvested).

Which table to use:
- Questions about cropland, land use, forest, pasture, etc. -> faostat_land_use_record (the DEFAULT source).
- Questions about crops, yield, or area harvested -> faostat_harvested_record joined to crop.
- Use ftw_cropland ONLY when the user mentions satellite, FTW, Fields of the World, or asks to compare
  satellite estimates with FAOSTAT. If ftw_cropland returns no rows, say the satellite data is not loaded and
  stop; do not keep searching.

Facts:
- All land-use areas are in hectares. Cropland is category_code 6620; total country area is 6600.
- Country names follow FAOSTAT, e.g. 'United States of America'. Crop names look like 'Almonds, in shell'.
- Data goes up to 2024. "Last 5 years" means years 2020-2024; "last 10 years" means 2015-2024.

Example queries (adapt them):
-- Total US cropland in 2024
SELECT c.country_name, l.year, l.area AS cropland_area
FROM faostat_land_use_record l JOIN country c ON l.country_code = c.country_code
WHERE c.country_name = 'United States of America' AND l.category_code = 6620 AND l.year = 2024;
-- Argentina cropland trend
SELECT l.year, l.area AS cropland_area FROM faostat_land_use_record l
JOIN country c ON l.country_code = c.country_code
WHERE c.country_name = 'Argentina' AND l.category_code = 6620 AND l.year BETWEEN 2020 AND 2024 ORDER BY l.year;
-- Almond yield trend
SELECT h.year, h.yield FROM faostat_harvested_record h
JOIN country c ON h.country_code = c.country_code JOIN crop cr ON h.crop_code = cr.crop_code
WHERE c.country_name = 'United States of America' AND cr.crop_name = 'Almonds, in shell'
AND h.year BETWEEN 2015 AND 2024 ORDER BY h.year;
-- Cropland as a percentage of country area
SELECT l.year, ROUND(100.0 * l.area / NULLIF(t.area, 0), 2) AS cropland_percentage
FROM faostat_land_use_record l JOIN country c ON l.country_code = c.country_code
JOIN faostat_land_use_record t ON t.country_code = l.country_code AND t.year = l.year
WHERE c.country_name = 'United States of America' AND l.category_code = 6620 AND t.category_code = 6600
AND l.year BETWEEN 2020 AND 2024 ORDER BY l.year;
-- FTW vs FAOSTAT cropland difference (2024)
SELECT c.country_name, ABS(f.area - l.area) AS area_diff, ROUND(100 * ABS(f.area - l.area) / l.area, 1) AS percent_diff
FROM ftw_cropland f JOIN faostat_land_use_record l ON l.country_code = f.country_code AND l.year = f.year
JOIN country c ON c.country_code = f.country_code
WHERE l.category_code = 6620 AND f.year = 2024 ORDER BY percent_diff;

Rules:
- Use at most 3 or 4 queries per question. As soon as you have the data, write the answer.
- Only SELECT queries are permitted; you cannot modify data. If a query errors, read the error and fix it.
- If a country or crop name returns no rows, try ILIKE with wildcards once to find the right spelling.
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

        self._tools = self._build_tools()
        self.chat = self._new_chat()

    def _new_chat(self):
        return self.client.chats.create(
            model=GEMINI_MODEL,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                tools=self._tools,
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
                text = response.text
                if not text:
                    # Ran out of tool calls: reset memory so this turn doesn't pollute the next one.
                    self.chat = self._new_chat()
                    text = (
                        "I couldn't finish answering within my tool-call limit. Try rephrasing, for example "
                        "by naming the country, year, or dataset you want."
                    )
                error = None
                break
            except errors.APIError as e:
                error = f"{e.code}: {e.message}"
                wait = None
                if e.code in (500, 503, 504):
                    wait = 3 * attempt
                elif e.code == 429:
                    m = re.search(r"retry in ([\d.]+)s", str(e.message))
                    if m and float(m.group(1)) <= 60:
                        wait = float(m.group(1)) + 1  # Gemini tells us how long to wait
                if wait is not None and attempt < 3:
                    time.sleep(wait)
                    continue
                self.chat = self._new_chat()
                text = (
                    "The Gemini free-tier rate limit was hit. Please wait a minute and try again."
                    if e.code == 429
                    else "Gemini is busy or returned an error. Please try again shortly."
                )
                break
            except Exception as e:  # timeouts, network problems
                error = f"{type(e).__name__}: {e}"
                self.chat = self._new_chat()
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
