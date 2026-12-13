"""Tests for deterministic dataset insight generation."""

import numpy as np
import pandas as pd

from app.services.insight_engine import generate_dataset_insights


def test_generates_dataset_quality_and_numeric_profiles():
    frame = pd.DataFrame({
        "revenue": [10, 11, 12, 13, 1000],
        "region": ["north", "south", "north", None, "west"],
        "units": [1, 1, 1, 1, 1],
    })
    result = generate_dataset_insights(frame)

    assert result["dataset"]["rows"] == 5
    assert result["dataset"]["columns"] == 3
    assert result["dataset"]["missing_cells"] == 1
    assert result["dataset"]["duplicate_rows"] == 0
    assert any(item["column"] == "revenue" for item in result["numeric_profiles"])
    assert any(item["type"] == "numeric_outliers" for item in result["anomalies"])
    assert any(item["title"] == "Missing values detected" for item in result["insights"])
    assert any(item["title"].startswith("Constant numeric field") for item in result["insights"])


def test_empty_dataset_returns_json_safe_report():
    result = generate_dataset_insights(pd.DataFrame(columns=["amount", "category"]))

    assert result["dataset"]["rows"] == 0
    assert result["dataset"]["columns"] == 2
    assert result["numeric_profiles"] == []
    assert result["anomalies"] == []


def test_constant_numeric_column_does_not_flag_all_values_as_outliers():
    result = generate_dataset_insights(pd.DataFrame({"score": [5, 5, 5, 5]}))

    assert result["anomalies"] == []
    assert result["numeric_profiles"][0]["outlier_count"] == 0


def test_infinite_values_are_excluded_from_numeric_statistics():
    result = generate_dataset_insights(pd.DataFrame({"metric": [1.0, 2.0, np.inf, -np.inf]}))

    profile = result["numeric_profiles"][0]
    assert profile["count"] == 2
    assert profile["mean"] == 1.5
