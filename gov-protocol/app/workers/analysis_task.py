from datetime import datetime
from app.workers.celery_app import celery_app
from app.database import SessionLocal
from app.models.meeting import Meeting, MeetingStatus
from app.models.transcript import TranscriptionSegment
from app.models.protocol import Protocol, Assignment, AssignmentStatus
from app.services.analysis import AnalysisService


@celery_app.task(bind=True, name="analyze_meeting")
def analyze_meeting(self, meeting_id: int):
    db = SessionLocal()
    try:
        segments = (
            db.query(TranscriptionSegment)
            .filter_by(meeting_id=meeting_id)
            .order_by(TranscriptionSegment.timestamp_start)
            .all()
        )
        if not segments:
            return {"error": "Нет сегментов для анализа"}

        full_text = "\n".join(
            f"[{s.timestamp_str}] {s.speaker_name}: {s.text}" for s in segments
        )

        svc = AnalysisService()
        result = svc.analyze(full_text)

        protocol = Protocol(
            meeting_id=meeting_id,
            summary=result.get("summary", ""),
            full_text=full_text,
        )
        db.add(protocol)
        db.flush()

        for item in result.get("assignments", []):
            deadline = None
            raw_date = item.get("срок")
            if raw_date:
                try:
                    deadline = datetime.strptime(raw_date, "%Y-%m-%d").date()
                except ValueError:
                    pass
            db.add(Assignment(
                protocol_id=protocol.id,
                responsible=item.get("ответственный", ""),
                task=item.get("задача", ""),
                deadline=deadline,
                status=AssignmentStatus.PENDING,
            ))

        meeting = db.get(Meeting, meeting_id)
        meeting.status = MeetingStatus.DONE
        db.commit()

        return {"protocol_id": protocol.id, "assignments": len(result.get("assignments", []))}
    finally:
        db.close()
