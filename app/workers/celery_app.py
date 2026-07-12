from celery import Celery
from celery.schedules import crontab

from app.config import settings

celery = Celery("akwaba", broker=settings.redis_url, backend=settings.redis_url)
celery.conf.timezone = "Africa/Abidjan"

celery.conf.beat_schedule = {
    "collecte-periodique": {
        "task": "app.workers.tasks.collecter_tous_les_comptes",
        "schedule": settings.collect_interval_minutes * 60.0,
    },
}

celery.autodiscover_tasks(["app.workers"])
