import os
import shutil
from fastapi import APIRouter, Depends, Request, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse, FileResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.meeting import Meeting, MeetingStatus
from app.models.transcript import TranscriptionSegment
from app.models.user import User, UserRole
from app.routers.auth import get_current_user
from app.config import settings

router = APIRouter(prefix="/meetings", tags=["recording"])
templates = Jinja2Templates(directory="app/templates")


@router.get("/{meeting_id}/record", response_class=HTMLResponse)
def record_page(
    meeting_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    meeting = db.get(Meeting, meeting_id)
    if not meeting:
        return RedirectResponse("/", status_code=302)
    segments = (
        db.query(TranscriptionSegment)
        .filter_by(meeting_id=meeting_id)
        .order_by(TranscriptionSegment.timestamp_start)
        .all()
    )
    return templates.TemplateResponse(request, "meeting_record.html", context={
        "current_user": current_user,
        "meeting": meeting,
        "segments": segments,
        "MeetingStatus": MeetingStatus,
        "can_edit": current_user.role in [UserRole.ADMIN, UserRole.STAFF],
    })


@router.post("/{meeting_id}/upload-audio")
async def upload_audio(
    meeting_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    meeting = db.get(Meeting, meeting_id)
    if not meeting:
        return JSONResponse({"error": "Не найдено"}, status_code=404)

    os.makedirs(settings.audio_dir, exist_ok=True)
    ext = os.path.splitext(file.filename or "audio.wav")[1] or ".wav"
    audio_path = os.path.join(settings.audio_dir, f"meeting_{meeting_id}{ext}")

    with open(audio_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    meeting.audio_path = audio_path
    meeting.status = MeetingStatus.TRANSCRIBING
    db.commit()

    # В тестовом режиме запускаем синхронно без Celery
    if settings.test_mode:
        _run_pipeline_sync(meeting_id)
    else:
        from app.workers.transcription_task import transcribe_meeting
        transcribe_meeting.delay(meeting_id)

    return JSONResponse({"status": "ok", "message": "Транскрипция запущена"})


def _run_pipeline_sync(meeting_id: int):
    """Синхронный запуск для тестового режима (без Redis/Celery)."""
    from app.database import SessionLocal
    from app.models.meeting import Meeting, MeetingStatus
    from app.models.transcript import TranscriptionSegment
    from app.models.protocol import Protocol, Assignment, AssignmentStatus
    from app.services.transcription import TranscriptionService
    from app.services.analysis import AnalysisService
    from datetime import datetime

    db = SessionLocal()
    try:
        meeting = db.get(Meeting, meeting_id)
        svc = TranscriptionService()
        segments = svc.transcribe_file(meeting.audio_path or "")

        for seg in segments:
            db.add(TranscriptionSegment(meeting_id=meeting_id, **seg))
        meeting.status = MeetingStatus.ANALYZING
        db.commit()

        full_text = "\n".join(
            f"[{s['timestamp_str']}] {s['speaker_name']}: {s['text']}" for s in segments
        )
        result = AnalysisService().analyze(full_text)

        protocol = Protocol(
            meeting_id=meeting_id,
            summary=result.get("summary", ""),
            full_text=full_text,
        )
        db.add(protocol)
        db.flush()

        for item in result.get("assignments", []):
            deadline = None
            raw = item.get("срок")
            if raw:
                try:
                    deadline = datetime.strptime(raw, "%Y-%m-%d").date()
                except ValueError:
                    pass
            db.add(Assignment(
                protocol_id=protocol.id,
                responsible=item.get("ответственный", ""),
                task=item.get("задача", ""),
                deadline=deadline,
                status=AssignmentStatus.PENDING,
            ))

        meeting.status = MeetingStatus.DONE
        db.commit()
    finally:
        db.close()


@router.post("/{meeting_id}/start-test")
def start_test_recording(
    meeting_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Быстрый тест: запустить pipeline с mock-данными без файла."""
    meeting = db.get(Meeting, meeting_id)
    if meeting:
        meeting.status = MeetingStatus.TRANSCRIBING
        db.commit()
        _run_pipeline_sync(meeting_id)
    return RedirectResponse(f"/meetings/{meeting_id}/record", status_code=302)


@router.post("/{meeting_id}/finish")
def finish_recording(
    meeting_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    meeting = db.get(Meeting, meeting_id)
    if meeting and meeting.status == MeetingStatus.RECORDING:
        meeting.status = MeetingStatus.TRANSCRIBING
        db.commit()
    return RedirectResponse(f"/meetings/{meeting_id}/record", status_code=302)


@router.get("/{meeting_id}/segments-html", response_class=HTMLResponse)
def segments_html(
    meeting_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Частичный HTML для htmx polling."""
    segments = (
        db.query(TranscriptionSegment)
        .filter_by(meeting_id=meeting_id)
        .order_by(TranscriptionSegment.timestamp_start)
        .all()
    )
    if not segments:
        return HTMLResponse('<p style="color:#6B7280;padding:20px 0;text-align:center">Ожидание транскрипции...</p>')
    html = ""
    for seg in segments:
        flag = "★ " if seg.is_flagged else ""
        html += f'''<div class="реплика">
  <div><span class="реплика-время">{seg.timestamp_str}</span>
  <span class="реплика-спикер">{seg.speaker_name}</span></div>
  <div style="margin-top:4px;line-height:1.5">{flag}{seg.text}</div>
</div>'''
    return HTMLResponse(html)


@router.post("/segments/{segment_id}/flag")
def flag_segment(
    segment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    seg = db.get(TranscriptionSegment, segment_id)
    if seg:
        seg.is_flagged = not seg.is_flagged
        db.commit()
    return JSONResponse({"flagged": seg.is_flagged if seg else False})


@router.get("/{meeting_id}/audio")
def serve_audio(
    meeting_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    meeting = db.get(Meeting, meeting_id)
    if meeting and meeting.audio_path and os.path.exists(meeting.audio_path):
        return FileResponse(meeting.audio_path)
    return JSONResponse({"error": "Файл не найден"}, status_code=404)
