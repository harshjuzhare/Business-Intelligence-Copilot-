from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import numpy as np
import pandas as pd

from app.core.database import get_db
from app.models.user import User
from app.api.dependencies import get_current_user
from app.api.datasets import get_owned_dataset, read_dataset
from app.services.insight_engine import generate_dataset_insights

router = APIRouter()


def _load_numeric_safe_dataset(dataset_id: int, user: User, db: Session) -> pd.DataFrame:
    dataset = get_owned_dataset(dataset_id, user, db)
    try:
        return read_dataset(dataset.file_path)
    except Exception as exc:
        raise HTTPException(status_code=422, detail="Unable to read this dataset") from exc


def _json_safe(value):
    """Convert pandas/numpy values, including NaN and infinity, to JSON-safe values."""
    if value is None or pd.isna(value):
        return None
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating, float)):
        number = float(value)
        return number if np.isfinite(number) else None
    if isinstance(value, (np.bool_,)):
        return bool(value)
    return value


@router.get("/{dataset_id}/summary")
def summary(
    dataset_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    df = _load_numeric_safe_dataset(dataset_id, user, db)
    numeric = df.select_dtypes(include="number")
    describe = numeric.describe().replace([np.inf, -np.inf], np.nan)

    numeric_summary = {
        str(column): {
            str(statistic): _json_safe(value)
            for statistic, value in stats.items()
        }
        for column, stats in describe.to_dict().items()
    }
    missing_values = {
        str(column): int(count)
        for column, count in df.isna().sum().items()
    }
    categorical_summary = {
        str(column): {
            "unique": int(df[column].nunique(dropna=True)),
            "top": _json_safe(df[column].mode(dropna=True).iloc[0])
            if not df[column].mode(dropna=True).empty else None,
        }
        for column in df.select_dtypes(exclude="number").columns
    }

    return {
        "shape": {"rows": int(len(df)), "columns": int(len(df.columns))},
        "numeric_summary": numeric_summary,
        "missing_values": missing_values,
        "categorical_summary": categorical_summary,
        "duplicate_rows": int(df.duplicated().sum()),
    }


@router.get("/{dataset_id}/correlation")
def correlation(
    dataset_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    df = _load_numeric_safe_dataset(dataset_id, user, db)
    numeric = df.select_dtypes(include="number")
    matrix = numeric.corr().replace([np.inf, -np.inf], np.nan)

    result = {
        str(column): {
            str(row): _json_safe(value)
            for row, value in values.items()
        }
        for column, values in matrix.to_dict().items()
    }
    return {"columns": [str(column) for column in numeric.columns], "correlation": result}



@router.get("/{dataset_id}/insights")
def dataset_insights(
    dataset_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Generate explainable data-quality, profile, and anomaly insights."""
    df = _load_numeric_safe_dataset(dataset_id, user, db)
    return generate_dataset_insights(df)
