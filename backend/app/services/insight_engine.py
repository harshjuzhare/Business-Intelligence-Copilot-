"""Deterministic profiling and anomaly insights for tabular business data."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd


def _safe_number(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def _numeric_insights(df: pd.DataFrame, max_columns: int = 12) -> tuple[list[dict], list[dict]]:
    profiles: list[dict] = []
    anomalies: list[dict] = []

    numeric = df.select_dtypes(include="number")
    for column in numeric.columns[:max_columns]:
        series = pd.to_numeric(numeric[column], errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
        if series.empty:
            profiles.append({
                "column": str(column), "count": 0, "mean": None,
                "median": None, "std": None, "min": None, "max": None,
                "outlier_count": 0, "outlier_percent": 0.0,
            })
            continue

        q1 = float(series.quantile(0.25))
        q3 = float(series.quantile(0.75))
        iqr = q3 - q1
        if iqr == 0:
            outlier_mask = pd.Series(False, index=series.index)
        else:
            outlier_mask = (series < q1 - 1.5 * iqr) | (series > q3 + 1.5 * iqr)
        outlier_count = int(outlier_mask.sum())
        profile = {
            "column": str(column),
            "count": int(series.count()),
            "mean": _safe_number(series.mean()),
            "median": _safe_number(series.median()),
            "std": _safe_number(series.std()),
            "min": _safe_number(series.min()),
            "max": _safe_number(series.max()),
            "outlier_count": outlier_count,
            "outlier_percent": round(outlier_count / len(series) * 100, 2),
        }
        profiles.append(profile)

        if outlier_count:
            anomalies.append({
                "type": "numeric_outliers",
                "severity": "high" if outlier_count / len(series) >= 0.05 else "medium",
                "column": str(column),
                "count": outlier_count,
                "message": (
                    f"{outlier_count} values in '{column}' fall outside the "
                    "1.5×IQR outlier fences."
                ),
            })

    return profiles, anomalies


def generate_dataset_insights(df: pd.DataFrame) -> dict:
    """Return a JSON-safe, explainable insight report without modifying the input."""
    row_count, column_count = df.shape
    total_cells = row_count * column_count
    missing_by_column = df.isna().sum()
    missing_total = int(missing_by_column.sum())
    duplicate_rows = int(df.duplicated().sum())

    data_quality: list[dict] = []
    for column, count in missing_by_column.items():
        count = int(count)
        if count:
            data_quality.append({
                "column": str(column),
                "missing_count": count,
                "missing_percent": round(count / max(row_count, 1) * 100, 2),
            })

    numeric_profiles, anomalies = _numeric_insights(df)
    insights: list[dict] = []

    if total_cells and missing_total:
        insights.append({
            "category": "data_quality",
            "severity": "high" if missing_total / total_cells >= 0.2 else "medium",
            "title": "Missing values detected",
            "description": (
                f"{missing_total:,} of {total_cells:,} cells "
                f"({missing_total / total_cells * 100:.2f}%) are empty."
            ),
            "recommendation": "Review missingness by column before analysis; choose an imputation or exclusion strategy based on the field meaning.",
        })
    elif total_cells:
        insights.append({
            "category": "data_quality",
            "severity": "low",
            "title": "No missing cells detected",
            "description": "Every cell in the loaded dataset has a value.",
            "recommendation": "Continue with duplicate, range, and business-rule validation.",
        })

    if duplicate_rows:
        insights.append({
            "category": "data_quality",
            "severity": "medium",
            "title": "Duplicate records detected",
            "description": f"{duplicate_rows:,} rows are exact duplicates.",
            "recommendation": "Confirm whether repeated records are valid transactions before removing them.",
        })

    for profile in numeric_profiles:
        if profile["count"] and profile["std"] == 0:
            insights.append({
                "category": "column_profile",
                "severity": "low",
                "title": f"Constant numeric field: {profile['column']}",
                "description": f"'{profile['column']}' has no variation across its non-empty numeric values.",
                "recommendation": "Check whether this field is useful for comparisons or predictive analysis.",
            })

    if anomalies:
        insights.append({
            "category": "anomaly",
            "severity": "medium",
            "title": "Potential numeric outliers",
            "description": f"Potential outliers were detected in {len(anomalies)} numeric field(s) using the 1.5×IQR rule.",
            "recommendation": "Inspect the flagged records and validate them against business context; do not remove outliers automatically.",
        })

    categorical_profiles = []
    for column in df.select_dtypes(exclude="number").columns[:12]:
        values = df[column].dropna()
        mode_values = values.mode()
        categorical_profiles.append({
            "column": str(column),
            "unique_count": int(values.nunique()),
            "top_value": str(mode_values.iloc[0])[:120] if not mode_values.empty else None,
            "top_value_count": int((values == mode_values.iloc[0]).sum()) if not mode_values.empty else 0,
        })

    return {
        "dataset": {
            "rows": int(row_count),
            "columns": int(column_count),
            "numeric_columns": int(len(df.select_dtypes(include="number").columns)),
            "categorical_columns": int(len(df.select_dtypes(exclude="number").columns)),
            "missing_cells": missing_total,
            "duplicate_rows": duplicate_rows,
        },
        "data_quality": data_quality[:25],
        "numeric_profiles": numeric_profiles,
        "categorical_profiles": categorical_profiles,
        "anomalies": anomalies[:25],
        "insights": insights,
        "methodology": {
            "outlier_detection": "1.5 × interquartile range (IQR) fences",
            "scope": "Descriptive profiling only; findings require business validation.",
        },
    }
