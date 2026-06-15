from datetime import date
from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.routers.auth import get_current_user
from app.services.search_service import SearchService

router = APIRouter(prefix="/search", tags=["search"])
templates = Jinja2Templates(directory="app/templates")


@router.get("", response_class=HTMLResponse)
def search(
    request: Request,
    q: str = "",
    date_from: str = "",
    date_to: str = "",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    results = []
    if q.strip():
        svc = SearchService(db=db)
        df = date.fromisoformat(date_from) if date_from else None
        dt = date.fromisoformat(date_to) if date_to else None
        results = svc.search(q.strip(), date_from=df, date_to=dt)

    return templates.TemplateResponse(request, "search_results.html", context={
        "current_user": current_user,
        "query": q,
        "results": results,
        "date_from": date_from,
        "date_to": date_to,
    })
