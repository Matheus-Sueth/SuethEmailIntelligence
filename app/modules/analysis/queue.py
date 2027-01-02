from rq import Retry
from rq.exceptions import NoSuchJobError
from rq.registry import FailedJobRegistry

from app.core.redis import get_queue

ANALYSIS_QUEUE = "email:realtime"


def enqueue_email_analysis(email_id: str, *, retry_failed: bool = False) -> None:
    queue = get_queue(ANALYSIS_QUEUE)
    job_id = f"email-analysis-{email_id}-v1"
    if retry_failed:
        registry = FailedJobRegistry(queue=queue)
        try:
            registry.remove(job_id, delete_job=True)
        except NoSuchJobError:
            pass
    queue.enqueue(
        "app.workers.tasks.analyze_email_task",
        email_id,
        job_id=job_id,
        job_timeout=600,
        result_ttl=0,
        failure_ttl=86400,
        retry=Retry(max=3, interval=[30, 120, 300]),
    )


def enqueue_conversation_analysis(conversation_id: str, trigger_email_id: str) -> None:
    queue = get_queue(ANALYSIS_QUEUE)
    queue.enqueue(
        "app.workers.tasks.analyze_conversation_task",
        conversation_id,
        job_id=f"conversation-analysis-{conversation_id}-{trigger_email_id}",
        job_timeout=600,
        result_ttl=0,
        failure_ttl=86400,
        retry=Retry(max=2, interval=[60, 180]),
    )
