from redis import Redis
from rq import Queue

from app.core.config import get_settings


def get_redis_connection() -> Redis:
    settings = get_settings()
    return Redis.from_url(settings.redis_url)


def get_pdf_queue() -> Queue:
    settings = get_settings()
    return Queue(settings.queue_name, connection=get_redis_connection())
