from datetime import UTC, datetime

from apscheduler.schedulers.blocking import BlockingScheduler

from app.config import get_settings
from app.core.redis import get_queue


def enqueue_heartbeat() -> None:
    get_queue("maintenance").enqueue(
        "app.workers.tasks.heartbeat",
        job_timeout=30,
        result_ttl=60,
        failure_ttl=3600,
    )


def main() -> None:
    scheduler = BlockingScheduler(timezone="UTC")
    scheduler.add_job(
        enqueue_heartbeat,
        trigger="interval",
        seconds=get_settings().scheduler_heartbeat_seconds,
        next_run_time=datetime.now(UTC),
        id="worker-heartbeat",
        max_instances=1,
        coalesce=True,
    )
    scheduler.start()


if __name__ == "__main__":
    main()
