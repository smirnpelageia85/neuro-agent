from celery import Celery
from app.config import settings

celery_app = Celery(
    "gov_protocol",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["app.workers.transcription_task", "app.workers.analysis_task"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    timezone="Asia/Kamchatka",
    enable_utc=True,
)
