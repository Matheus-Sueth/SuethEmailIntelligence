import logging
from datetime import UTC, datetime

from apscheduler.schedulers.blocking import BlockingScheduler
from redis.exceptions import RedisError
from rq.exceptions import DuplicateJobError
from sqlmodel import Session, select

from app.config import get_settings
from app.core.database import engine
from app.core.redis import get_queue
from app.modules.analysis.queue import enqueue_email_analysis
from app.modules.processing.models import EmailRecord


def enqueue_heartbeat() -> None:
    get_queue("maintenance").enqueue(
        "app.workers.tasks.heartbeat",
        job_timeout=30,
        result_ttl=60,
        failure_ttl=3600,
    )


def enqueue_pending_analyses() -> None:
    """Recover analysis jobs that remained pending after a queue outage."""
    if not get_settings().email_analysis_auto_enqueue:
        return
    with Session(engine) as session:
        pending_ids = session.exec(
            select(EmailRecord.id)
            .where(EmailRecord.analysis_status == "PENDING")
            .order_by(EmailRecord.imported_at)
            .limit(50)
        ).all()
    for email_id in pending_ids:
        try:
            enqueue_email_analysis(email_id)
        except (RedisError, DuplicateJobError):
            logging.getLogger(__name__).warning("Unable to dispatch a pending email analysis")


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
    scheduler.add_job(
        enqueue_pending_analyses,
        trigger="interval",
        seconds=30,
        next_run_time=datetime.now(UTC),
        id="dispatch-pending-email-analyses",
        max_instances=1,
        coalesce=True,
    )
    scheduler.start()


if __name__ == "__main__":
    main()
