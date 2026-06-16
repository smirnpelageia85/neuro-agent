from datetime import date
from sqlalchemy.orm import Session
from sqlalchemy import or_
from app.models.transcript import TranscriptionSegment
from app.models.meeting import Meeting, MeetingStatus
from app.models.protocol import Protocol


class SearchService:
    def __init__(self, db: Session):
        self.db = db

    def search(
        self,
        query: str,
        date_from: date = None,
        date_to: date = None,
        meeting_id: int = None,
    ) -> list[dict]:
        results = []
        q = query.strip()
        if not q:
            return results

        # Поиск по сегментам транскрипции
        seg_q = (
            self.db.query(TranscriptionSegment, Meeting)
            .join(Meeting, TranscriptionSegment.meeting_id == Meeting.id)
            .filter(Meeting.status == MeetingStatus.DONE)
            .filter(TranscriptionSegment.text.ilike(f"%{q}%"))
        )
        if date_from:
            seg_q = seg_q.filter(Meeting.date >= date_from)
        if date_to:
            seg_q = seg_q.filter(Meeting.date <= date_to)
        if meeting_id:
            seg_q = seg_q.filter(TranscriptionSegment.meeting_id == meeting_id)

        for seg, mtg in seg_q.limit(30).all():
            idx = seg.text.lower().find(q.lower())
            snippet = seg.text
            if idx >= 0:
                start = max(0, idx - 40)
                end = min(len(seg.text), idx + len(q) + 40)
                snippet = (
                    ("..." if start > 0 else "")
                    + seg.text[start:end]
                    + ("..." if end < len(seg.text) else "")
                )
            results.append({
                "type": "transcript",
                "meeting_id": mtg.id,
                "meeting_title": mtg.title,
                "meeting_date": mtg.date,
                "speaker": seg.speaker_name,
                "timestamp": seg.timestamp_str,
                "snippet": snippet,
                "highlight": q,
            })

        # Поиск по протоколам
        proto_q = (
            self.db.query(Protocol, Meeting)
            .join(Meeting, Protocol.meeting_id == Meeting.id)
            .filter(or_(
                Protocol.summary.ilike(f"%{q}%"),
                Protocol.full_text.ilike(f"%{q}%"),
            ))
        )
        if date_from:
            proto_q = proto_q.filter(Meeting.date >= date_from)
        if date_to:
            proto_q = proto_q.filter(Meeting.date <= date_to)

        seen_ids = {r["meeting_id"] for r in results}
        for proto, mtg in proto_q.limit(10).all():
            if mtg.id not in seen_ids:
                results.append({
                    "type": "protocol",
                    "meeting_id": mtg.id,
                    "meeting_title": mtg.title,
                    "meeting_date": mtg.date,
                    "speaker": "",
                    "timestamp": "",
                    "snippet": proto.summary[:200] + ("..." if len(proto.summary) > 200 else ""),
                    "highlight": q,
                })

        results.sort(key=lambda r: r["meeting_date"], reverse=True)
        return results
