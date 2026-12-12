from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from pathlib import Path
from app.core.database import get_db
from app.models.user import User
from app.api.dependencies import get_current_user
from app.api.datasets import get_owned_dataset, read_dataset

router = APIRouter()

@router.get("/{dataset_id}/csv")
def export_csv(dataset_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    dataset = get_owned_dataset(dataset_id, user, db)
    df = read_dataset(dataset.file_path)
    output = Path(dataset.file_path).with_name(f"export_{dataset.id}.csv")
    df.to_csv(output, index=False)
    return FileResponse(output, filename=f"{Path(dataset.filename).stem}_export.csv",
                        media_type="text/csv")
