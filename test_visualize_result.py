
from app.tools import visualize_result


def test_line_chart():
    result = {
        "columns": ["year", "area"],
        "rows": [
            {"year": 2022, "area": 1500},
            {"year": 2023, "area": 1600},
            {"year": 2024, "area": 1700}
        ],
        "row_count": 3
    }

    figure = visualize_result(result)

    assert figure is not None
    assert figure.data[0].type == "scatter"


def test_bar_chart():
    result = {
        "columns": ["country_name", "area"],
        "rows": [
            {"country_name": "USA", "area": 5000},
            {"country_name": "Brazil", "area": 4000},
            {"country_name": "Argentina", "area": 3000}
        ],
        "row_count": 3
    }

    figure = visualize_result(result)

    assert figure is not None
    assert figure.data[0].type == "bar"


def test_empty_results():
    result = {
        "columns": [],
        "rows": [],
        "row_count": 0
    }

    assert visualize_result(result) is None


def test_single_row():
    result = {
        "columns": ["year", "area"],
        "rows": [
            {"year": 2024, "area": 5000}
        ],
        "row_count": 1
    }

    assert visualize_result(result) is None
