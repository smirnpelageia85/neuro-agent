from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.routers.auth import get_current_user
from app.services.export_service import generate_docx, generate_pdf_html

router = APIRouter(prefix="/export", tags=["export"])


@router.get("/{meeting_id}/docx")
def export_docx(
    meeting_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    data = generate_docx(meeting_id, db)
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f"attachment; filename=protocol_{meeting_id}.docx"},
    )


@router.get("/{meeting_id}/pdf")
def export_pdf(
    meeting_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        from weasyprint import HTML
        html = generate_pdf_html(meeting_id, db)
        pdf = HTML(string=html).write_pdf()
        return Response(
            content=pdf,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=protocol_{meeting_id}.pdf"},
        )
    except ImportError:
        # WeasyPrint не установлен — вернуть HTML как fallback
        html = generate_pdf_html(meeting_id, db)
        return Response(
            content=html.encode("utf-8"),
            media_type="text/html",
            headers={"Content-Disposition": f"inline; filename=protocol_{meeting_id}.html"},
        )
