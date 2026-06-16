from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.meeting import Meeting
from app.models.protocol import Protocol, Assignment, AssignmentStatus
from app.models.transcript import TranscriptionSegment
from app.models.user import User, UserRole
from app.routers.auth import get_current_user

router = APIRouter(prefix="/protocols", tags=["protocols"])
templates = Jinja2Templates(directory="app/templates")


@router.get("/{meeting_id}", response_class=HTMLResponse)
def view_protocol(
    meeting_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    meeting = db.get(Meeting, meeting_id)
    protocol = db.query(Protocol).filter_by(meeting_id=meeting_id).first()
    assignments = (
        db.query(Assignment).filter_by(protocol_id=protocol.id).all()
        if protocol
        else []
    )
    segments = (
        db.query(TranscriptionSegment)
        .filter_by(meeting_id=meeting_id)
        .order_by(TranscriptionSegment.timestamp_start)
        .all()
        if current_user.role != UserRole.READER
        else []
    )
    return templates.TemplateResponse(request, "protocol_view.html", context={
        "current_user": current_user,
        "meeting": meeting,
        "protocol": protocol,
        "assignments": assignments,
        "segments": segments,
        "AssignmentStatus": AssignmentStatus,
        "can_edit": current_user.role in [UserRole.ADMIN, UserRole.STAFF],
        "UserRole": UserRole,
    })


@router.post("/assignments/{assignment_id}/confirm")
def confirm_assignment(
    assignment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    a = db.get(Assignment, assignment_id)
    if a:
        a.status = AssignmentStatus.CONFIRMED
        a.confirmed_by_id = current_user.id
        db.commit()
    return JSONResponse({"status": "confirmed"})
