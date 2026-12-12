from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.core.database import get_db
from app.models.user import User
from app.models.dataset import Dataset
from app.api.dependencies import get_current_user

router = APIRouter()

@router.get("/overview")
def overview(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    datasets = db.query(Dataset).filter(Dataset.owner_id == user.id).all()
    return {
        "total_datasets": len(datasets),
        "total_rows": sum(d.rows for d in datasets),
        "total_columns": sum(d.columns for d in datasets),
        "recent_datasets": [
            {"id": d.id, "filename": d.filename, "rows": d.rows, "columns": d.columns}
            for d in datasets[-5:]
        ]
    }
