from rq import Worker
from rq.serializers import JSONSerializer

from app.core.redis import QUEUE_NAMES, get_redis


def main() -> None:
    worker = Worker(list(QUEUE_NAMES), connection=get_redis(), serializer=JSONSerializer)
    worker.work(with_scheduler=True)


if __name__ == "__main__":
    main()
