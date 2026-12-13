from typing import Literal

import numpy as np
import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.datasets import get_owned_dataset, read_dataset
from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.user import User

router = APIRouter()


@router.get("/{dataset_id}/columns")
def get_visualization_columns(
    dataset_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Return column metadata needed to configure a chart."""
    dataset = get_owned_dataset(dataset_id, user, db)
    try:
        df = read_dataset(dataset.file_path)
    except Exception:
        raise HTTPException(status_code=422, detail="Unable to read this dataset")

    columns = []
    for name in df.columns:
        series = df[name]
        columns.append(
            {
                "name": str(name),
                "dtype": str(series.dtype),
                "numeric": bool(pd.api.types.is_numeric_dtype(series)),
                "null_count": int(series.isna().sum()),
                "unique_count": int(series.nunique(dropna=True)),
            }
        )

    return {"dataset_id": dataset_id, "columns": columns}


@router.get("/{dataset_id}/chart")
def create_chart_data(
    dataset_id: int,
    chart_type: Literal["bar", "line", "pie", "histogram"] = Query(...),
    x_column: str | None = Query(None),
    y_column: str | None = Query(None),
    limit: int = Query(20, ge=1, le=100),
    bins: int = Query(10, ge=5, le=50),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Return chart-ready data. Bar/line/pie charts group by x_column and
    optionally aggregate y_column; histograms require a numeric y_column.
    """
    dataset = get_owned_dataset(dataset_id, user, db)
    try:
        df = read_dataset(dataset.file_path)
    except Exception:
        raise HTTPException(status_code=422, detail="Unable to read this dataset")

    if df.empty:
        raise HTTPException(status_code=422, detail="Dataset contains no rows")

    if chart_type == "histogram":
        column = y_column or x_column
        if not column or column not in df.columns:
            raise HTTPException(status_code=400, detail="Select a valid numeric column")
        values = pd.to_numeric(df[column], errors="coerce").dropna()
        if values.empty:
            raise HTTPException(status_code=422, detail="Selected column has no numeric values")
        counts, edges = np.histogram(values.to_numpy(), bins=bins)
        data = [
            {
                "label": f"{edges[i]:.4g} – {edges[i + 1]:.4g}",
                "value": int(counts[i]),
            }
            for i in range(len(counts))
        ]
        return {
            "dataset_id": dataset_id,
            "chart_type": chart_type,
            "x_column": column,
            "y_column": None,
            "data": data,
        }

    if not x_column or x_column not in df.columns:
        raise HTTPException(status_code=400, detail="Select a valid X-axis column")
    if y_column and y_column not in df.columns:
        raise HTTPException(status_code=400, detail="Selected Y-axis column does not exist")

    work = df[[x_column] + ([y_column] if y_column and y_column != x_column else [])].copy()
    work[x_column] = work[x_column].fillna("(Missing)").astype(str)

    if y_column and y_column != x_column:
        if not pd.api.types.is_numeric_dtype(work[y_column]):
            raise HTTPException(status_code=400, detail="Y-axis column must be numeric")
        grouped = (
            work.groupby(x_column, dropna=False)[y_column]
            .sum()
            .sort_values(ascending=False)
            .head(limit)
        )
        data = [{"label": str(label), "value": float(value)} for label, value in grouped.items()]
    else:
        grouped = work[x_column].value_counts().head(limit)
        data = [{"label": str(label), "value": int(value)} for label, value in grouped.items()]

    if not data:
        raise HTTPException(status_code=422, detail="No chart data available")

    return {
        "dataset_id": dataset_id,
        "chart_type": chart_type,
        "x_column": x_column,
        "y_column": y_column,
        "aggregation": "sum" if y_column and y_column != x_column else "count",
        "data": data,
    }
