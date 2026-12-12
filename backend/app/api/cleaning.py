from pathlib import Path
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
    missing_strategy: str = "mean"
    remove_duplicates: bool = True

@router.post("/{dataset_id}")
def clean_dataset(dataset_id: int, options: CleaningRequest,
                  db: Session = Depends(get_db),
                  user: User = Depends(get_current_user)):
    dataset = get_owned_dataset(dataset_id, user, db)
    df = read_dataset(dataset.file_path)
    before = len(df)

    if options.remove_duplicates:
        df = df.drop_duplicates()

    if options.missing_strategy == "drop":
        df = df.dropna()
    elif options.missing_strategy in ("mean", "median", "mode"):
        for col in df.columns:
            if df[col].isna().any():
                if pd.api.types.is_numeric_dtype(df[col]):
                    value = df[col].mean() if options.missing_strategy == "mean" else df[col].median()
                    if options.missing_strategy == "mode":
                        modes = df[col].mode()
                        value = modes.iloc[0] if not modes.empty else 0
                else:
                    modes = df[col].mode()
                    value = modes.iloc[0] if not modes.empty else "Unknown"
                df[col] = df[col].fillna(value)
    else:
        raise HTTPException(400, "Strategy must be mean, median, mode or drop")

    output = Path(dataset.file_path).with_name(
        Path(dataset.file_path).stem + "_cleaned.csv"
    )
    df.to_csv(output, index=False)
    return {
        "message": "Cleaning completed",
        "original_rows": before,
        "cleaned_rows": len(df),
        "removed_rows": before - len(df),
        "cleaned_file": str(output)
    }
