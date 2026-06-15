from fastapi import APIRouter, Depends, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.meeting import Meeting, MeetingFormat, MeetingStatus
from app.models.user import User
from app.routers.auth import get_current_user

router = APIRouter(tags=["meetings"])
templates = Jinja2Templates(directory="app/templates")


@router.get("/", response_class=HTMLResponse)
def dashboard(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    meetings = db.query(Meeting).order_by(Meeting.date.desc()).limit(50).all()
    return templates.TemplateResponse(request, "dashboard.html", context={
        "current_user": current_user,
        "meetings": meetings,
        "MeetingStatus": MeetingStatus,
    })


@router.get("/meetings/new", response_class=HTMLResponse)
def new_meeting_form(
    request: Request,
    current_user: User = Depends(get_current_user),
):
    return templates.TemplateResponse(request, "meeting_new.html", context={
        "current_user": current_user,
        "formats": MeetingFormat,
    })


@router.post("/meetings/new")
def create_meeting(
    request: Request,
    title: str = Form(...),
    format: str = Form(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    meeting = Meeting(
        title=title,
        format=MeetingFormat(format),
        created_by_id=current_user.id,
    )
    db.add(meeting)
    db.commit()
    db.refresh(meeting)
    return RedirectResponse(url=f"/meetings/{meeting.id}/record", status_code=302)
