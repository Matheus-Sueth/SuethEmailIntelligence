from functools import lru_cache

from redis import Redis
from rq import Queue
from rq.serializers import JSONSerializer

from app.config import get_settings

QUEUE_NAMES = ("email:realtime", "email:manual", "email:historical", "maintenance")


@lru_cache
def get_redis() -> Redis:
    return Redis.from_url(get_settings().redis_url, decode_responses=False)


def get_queue(name: str = "maintenance") -> Queue:
    if name not in QUEUE_NAMES:
        raise ValueError(f"Unsupported queue: {name}")
    return Queue(name, connection=get_redis(), serializer=JSONSerializer)
