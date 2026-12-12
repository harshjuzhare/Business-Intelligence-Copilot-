from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.user import User
from app.api.dependencies import get_current_user
from app.api.datasets import get_owned_dataset, read_dataset

router = APIRouter()

@router.get("/{dataset_id}/summary")
def summary(dataset_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    dataset = get_owned_dataset(dataset_id, user, db)
    df = read_dataset(dataset.file_path)
    return {
        "shape": {"rows": len(df), "columns": len(df.columns)},
        "numeric_summary": df.describe().replace({float("nan"): None}).to_dict(),
        "missing_values": df.isna().sum().to_dict()
    }

@router.get("/{dataset_id}/correlation")
def correlation(dataset_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    dataset = get_owned_dataset(dataset_id, user, db)
    df = read_dataset(dataset.file_path)
    numeric = df.select_dtypes(include="number")
    return {"columns": list(numeric.columns),
            "correlation": numeric.corr().fillna(0).to_dict()}
