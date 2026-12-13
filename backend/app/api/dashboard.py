from sqlalchemy import func
from sqlalchemy.orm import Session
from fastapi import APIRouter, Depends

from app.core.database import get_db
from app.models.user import User
from app.models.dataset import Dataset
from app.api.dependencies import get_current_user

router = APIRouter()


@router.get("/overview")
def overview(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = db.query(Dataset).filter(Dataset.owner_id == user.id)
    total_datasets, total_rows, total_columns = (
        query.with_entities(
            func.count(Dataset.id),
            func.coalesce(func.sum(Dataset.rows), 0),
            func.coalesce(func.sum(Dataset.columns), 0),
        ).one()
    )
    recent_datasets = (
        query.order_by(Dataset.created_at.desc(), Dataset.id.desc())
        .limit(5)
        .all()
    )

    return {
        "total_datasets": int(total_datasets),
        "total_rows": int(total_rows),
        "total_columns": int(total_columns),
        "recent_datasets": [
            {
                "id": dataset.id,
                "filename": dataset.filename,
                "rows": dataset.rows,
                "columns": dataset.columns,
                "created_at": dataset.created_at.isoformat() if dataset.created_at else None,
            }
            for dataset in recent_datasets
        ],
    }
