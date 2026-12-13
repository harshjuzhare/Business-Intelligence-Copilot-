from pathlib import Path
import logging
import uuid
import math

import pandas as pd
from fastapi import (
    APIRouter,
    Depends,
    UploadFile,
    File,
    HTTPException,
    Query
)
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.config import UPLOAD_DIR, MAX_UPLOAD_SIZE
from app.models.dataset import Dataset
from app.models.user import User
from app.api.dependencies import get_current_user

router = APIRouter()
logger = logging.getLogger(__name__)


def get_owned_dataset(dataset_id, user, db):
    dataset = db.get(Dataset, dataset_id)

    if not dataset or dataset.owner_id != user.id:
        raise HTTPException(404, "Dataset not found")

    return dataset


def read_dataset(path):
    if str(path).lower().endswith(".csv"):
        return pd.read_csv(path)

    return pd.read_excel(path)


@router.post("/upload")
async def upload_dataset(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    suffix = Path(file.filename).suffix.lower()

    if suffix not in [".csv", ".xlsx"]:
        raise HTTPException(
            400,
            "Only CSV and XLSX files are supported"
        )

    content = await file.read(MAX_UPLOAD_SIZE + 1)

    if len(content) > MAX_UPLOAD_SIZE:
        raise HTTPException(413, f"File exceeds the {MAX_UPLOAD_SIZE // (1024 * 1024)} MB upload limit")

    if not content:
        raise HTTPException(400, "Empty file")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    safe_name = f"{uuid.uuid4().hex}{suffix}"
    path = UPLOAD_DIR / safe_name

    path.write_bytes(content)

    try:
        df = read_dataset(path)

    except Exception:
        path.unlink(missing_ok=True)
        raise HTTPException(400, "Could not read dataset")

    dataset = Dataset(
        filename=Path(file.filename).name,
        file_path=str(path),
        rows=len(df),
        columns=len(df.columns),
        owner_id=user.id
    )

    db.add(dataset)
    try:
        db.commit()
        db.refresh(dataset)
    except Exception as exc:
        db.rollback()
        path.unlink(missing_ok=True)
        logger.exception(
            "Failed to save dataset metadata for uploaded file %s",
            file.filename
        )
        raise HTTPException(
            status_code=500,
            detail="Could not save dataset metadata"
        ) from exc

    return {
        "id": dataset.id,
        "filename": dataset.filename,
        "rows": dataset.rows,
        "columns": dataset.columns
    }


@router.get("/")
def list_datasets(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    return (
        db.query(Dataset)
        .filter(Dataset.owner_id == user.id)
        .all()
    )


# PAGINATED DATASET PREVIEW
@router.get("/{dataset_id}/preview")
def preview_dataset(
    dataset_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str = Query(""),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    dataset = get_owned_dataset(dataset_id, user, db)

    df = read_dataset(dataset.file_path)

    total_rows = len(df)

    # Search across all columns
    if search.strip():
        search_df = df.astype(str)

        mask = search_df.apply(
            lambda column: column.str.contains(
                search.strip(),
                case=False,
                regex=False,
                na=False
            )
        ).any(axis=1)

        df = df[mask]

    filtered_rows = len(df)

    total_pages = max(
        1,
        math.ceil(filtered_rows / page_size)
    )

    if page > total_pages:
        page = total_pages

    start = (page - 1) * page_size
    end = start + page_size

    paginated_df = df.iloc[start:end].fillna("")

    return {
        "columns": [str(col) for col in paginated_df.columns],
        "data": paginated_df.to_dict(orient="records"),
        "total_rows": total_rows,
        "filtered_rows": filtered_rows,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages
    }


@router.get("/{dataset_id}/statistics")
def dataset_statistics(
    dataset_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    dataset = get_owned_dataset(dataset_id, user, db)

    df = read_dataset(dataset.file_path)

    return {
        "rows": len(df),
        "columns": len(df.columns),
        "missing_values": int(df.isna().sum().sum()),
        "duplicates": int(df.duplicated().sum()),
        "column_types": {
            str(k): str(v)
            for k, v in df.dtypes.items()
        }
    }


@router.delete("/{dataset_id}")
def delete_dataset(
    dataset_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    dataset = get_owned_dataset(dataset_id, user, db)

    Path(dataset.file_path).unlink(missing_ok=True)

    db.delete(dataset)
    db.commit()

    return {"message": "Dataset deleted"}