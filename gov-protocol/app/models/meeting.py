import enum
from datetime import datetime
from sqlalchemy import String, Enum, Integer, ForeignKey, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class MeetingFormat(str, enum.Enum):
    IN_PERSON = "in_person"
    VKS = "vks"
    MIXED = "mixed"
    PHONE = "phone"
    MOBILE = "mobile"


class MeetingStatus(str, enum.Enum):
    PLANNED = "planned"
    RECORDING = "recording"
    TRANSCRIBING = "transcribing"
    ANALYZING = "analyzing"
    DONE = "done"


class Meeting(Base):
    __tablename__ = "meetings"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(300))
    format: Mapped[MeetingFormat] = mapped_column(Enum(MeetingFormat))
    status: Mapped[MeetingStatus] = mapped_column(Enum(MeetingStatus), default=MeetingStatus.PLANNED)
    date: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    audio_path: Mapped[str] = mapped_column(String(500), default="")
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    notes: Mapped[str] = mapped_column(Text, default="")


class Participant(Base):
    __tablename__ = "participants"

    id: Mapped[int] = mapped_column(primary_key=True)
    meeting_id: Mapped[int] = mapped_column(ForeignKey("meetings.id"), index=True)
    full_name: Mapped[str] = mapped_column(String(200))
    position: Mapped[str] = mapped_column(String(200), default="")
    channel_id: Mapped[int] = mapped_column(Integer, default=0)
