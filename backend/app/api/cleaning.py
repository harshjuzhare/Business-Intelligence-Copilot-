from pathlib import Path
from typing import Literal
import uuid

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.user import User
from app.api.dependencies import get_current_user
from app.api.datasets import get_owned_dataset, read_dataset

router = APIRouter()


class CleaningRequest(BaseModel):
    missing_strategy: Literal["mean", "median", "mode", "drop"] = "mean"
    remove_duplicates: bool = True


@router.post("/{dataset_id}")
def clean_dataset(
    dataset_id: int,
    options: CleaningRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    dataset = get_owned_dataset(dataset_id, user, db)
    try:
        df = read_dataset(dataset.file_path)
    except Exception as exc:
        raise HTTPException(status_code=422, detail="Unable to read this dataset") from exc

    original_rows = len(df)
    original_missing = int(df.isna().sum().sum())
    original_duplicates = int(df.duplicated().sum())

    if options.remove_duplicates:
        df = df.drop_duplicates()

    if options.missing_strategy == "drop":
        df = df.dropna()
    else:
        for column in df.columns:
            missing_count = int(df[column].isna().sum())
            if not missing_count:
                continue

            values = df[column].dropna()
            if values.empty:
                # A fully empty column cannot be imputed from its own values.
                fill_value = "Unknown" if not pd.api.types.is_numeric_dtype(df[column]) else 0
            elif options.missing_strategy == "mean" and pd.api.types.is_numeric_dtype(df[column]):
                fill_value = values.mean()
            elif options.missing_strategy == "median" and pd.api.types.is_numeric_dtype(df[column]):
                fill_value = values.median()
            else:
                modes = values.mode(dropna=True)
                fill_value = modes.iloc[0] if not modes.empty else (
                    "Unknown" if not pd.api.types.is_numeric_dtype(df[column]) else 0
                )

            df[column] = df[column].fillna(fill_value)

    source_path = Path(dataset.file_path)
    output = source_path.with_name(f"{source_path.stem}_cleaned_{uuid.uuid4().hex[:8]}.csv")
    try:
        df.to_csv(output, index=False)
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Could not write cleaned dataset") from exc

    return {
        "message": "Cleaning completed",
        "dataset_id": dataset.id,
        "original_rows": int(original_rows),
        "cleaned_rows": int(len(df)),
        "removed_rows": int(original_rows - len(df)),
        "original_missing_values": original_missing,
        "remaining_missing_values": int(df.isna().sum().sum()),
        "original_duplicates": original_duplicates,
        "remaining_duplicates": int(df.duplicated().sum()),
        "missing_strategy": options.missing_strategy,
        "cleaned_file": output.name,
    }
