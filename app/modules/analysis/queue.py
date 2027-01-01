from rq import Retry

from app.core.redis import get_queue

ANALYSIS_QUEUE = "email:realtime"


def enqueue_email_analysis(email_id: str) -> None:
    get_queue(ANALYSIS_QUEUE).enqueue(
        "app.workers.tasks.analyze_email_task",
        email_id,
        job_id=f"email-analysis-{email_id}-v1",
        job_timeout=600,
        result_ttl=0,
        failure_ttl=86400,
        retry=Retry(max=3, interval=[30, 120, 300]),
    )
