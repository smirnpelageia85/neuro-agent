from app.workers.celery_app import celery_app
from app.database import SessionLocal
from app.models.meeting import Meeting, MeetingStatus
from app.models.transcript import TranscriptionSegment
from app.services.transcription import TranscriptionService


@celery_app.task(bind=True, name="transcribe_meeting")
def transcribe_meeting(self, meeting_id: int):
    db = SessionLocal()
    try:
        meeting = db.get(Meeting, meeting_id)
        if not meeting:
            return {"error": "Совещание не найдено"}

        meeting.status = MeetingStatus.TRANSCRIBING
        db.commit()

        svc = TranscriptionService()
        segments = svc.transcribe_file(meeting.audio_path or "")

        for seg in segments:
            db.add(TranscriptionSegment(meeting_id=meeting_id, **seg))

        meeting.status = MeetingStatus.ANALYZING
        db.commit()

        from app.workers.analysis_task import analyze_meeting
        analyze_meeting.delay(meeting_id)

        return {"segments": len(segments)}
    finally:
        db.close()
