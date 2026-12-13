import pandas as pd

from app.services.pdf_report import generate_pdf_report


def test_pdf_report_has_valid_pdf_signature():
    frame = pd.DataFrame({
        "revenue": [100, 120, 130, 900],
        "region": ["North", "South", "North", "West"],
    })
    result = generate_pdf_report(frame, "sales.csv")

    assert result.startswith(b"%PDF-")
    assert len(result) > 500


def test_pdf_report_handles_empty_dataframe():
    frame = pd.DataFrame(columns=["amount", "category"])
    result = generate_pdf_report(frame, "empty.csv")

    assert result.startswith(b"%PDF-")
