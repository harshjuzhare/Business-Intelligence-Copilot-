from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.orm import Session
from io import BytesIO

from app.core.database import get_db
from app.models.user import User
from app.api.dependencies import get_current_user
from app.api.datasets import get_owned_dataset, read_dataset
from app.services.pdf_report import generate_pdf_report

router = APIRouter()


@router.get("/{dataset_id}/csv")
def export_csv(dataset_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    dataset = get_owned_dataset(dataset_id, user, db)
    df = read_dataset(dataset.file_path)
    output = Path(dataset.file_path).with_name(f"export_{dataset.id}.csv")
    df.to_csv(output, index=False)
    return FileResponse(output, filename=f"{Path(dataset.filename).stem}_export.csv",
                        media_type="text/csv")


@router.get("/{dataset_id}/pdf")
def export_pdf(
    dataset_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Generate and download an authenticated, owner-scoped PDF analysis report."""
    dataset = get_owned_dataset(dataset_id, user, db)
    try:
        df = read_dataset(dataset.file_path)
        pdf_bytes = generate_pdf_report(df, dataset.filename)
    except Exception as exc:
        raise HTTPException(status_code=422, detail="Unable to generate report for this dataset") from exc

    filename = f"{Path(dataset.filename).stem}_business_report.pdf"
    return StreamingResponse(
        BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
