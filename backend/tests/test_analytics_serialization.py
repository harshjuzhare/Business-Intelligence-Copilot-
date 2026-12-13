"""Unit tests for JSON-safe analytics value conversion."""

import os

# The API module creates an SQLAlchemy engine during import. Use an isolated
# SQLite URL so these unit tests do not require a running PostgreSQL server.
os.environ.setdefault("DATABASE_URL", "sqlite://")

import numpy as np
import pandas as pd
import pytest

from app.api.analytics import _json_safe


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, None),
        (float("nan"), None),
        (float("inf"), None),
        (float("-inf"), None),
        (np.float64(2.5), 2.5),
        (np.int64(7), 7),
        (np.bool_(True), True),
        ("revenue", "revenue"),
    ],
)
def test_json_safe_converts_values(value, expected):
    assert _json_safe(value) == expected


def test_json_safe_handles_pandas_missing_value():
    assert _json_safe(pd.NA) is None
