"""
Celery configuration and task definitions
"""
from celery import Celery
from app.core.config import settings

# Create Celery instance
celery_app = Celery(
    'k_trainer_agent',
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=['app.tasks']
)

# Configure Celery
celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    worker_concurrency=settings.WORKER_CONCURRENCY,
    task_time_limit=settings.TASK_TIME_LIMIT,
    task_soft_time_limit=settings.TASK_SOFT_TIME_LIMIT,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=100,
    result_expires=3600,
)

# Task routing
celery_app.conf.task_routes = {
    'app.tasks.image.*': {'queue': 'image_processing'},
    'app.tasks.training.*': {'queue': 'training'},
    'app.tasks.agent.*': {'queue': 'agents'},
}

# Beat schedule for periodic tasks (if needed)
celery_app.conf.beat_schedule = {
    # Example: cleanup old temp files every hour
    'cleanup-temp-files': {
        'task': 'app.tasks.maintenance.cleanup_temp_files',
        'schedule': 3600.0,
    },
}
