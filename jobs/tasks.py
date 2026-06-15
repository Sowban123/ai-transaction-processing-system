import logging
from celery import shared_task
from django.utils import timezone

logger = logging.getLogger("jobs")


@shared_task(bind=True, max_retries=3)
def process_transaction_job(self, job_id):
    from .models import Job, JobStatus
    from services.job_processor import JobProcessor

    logger.info(f"Starting processing for job_id={job_id}")

    try:
        job = Job.objects.get(id=job_id)
    except Job.DoesNotExist:
        logger.error(f"Job not found: job_id={job_id}")
        return

    try:
        job.status = JobStatus.PROCESSING
        job.save(update_fields=["status"])

        processor = JobProcessor(job)
        processor.run()

        logger.info(f"Job completed: job_id={job_id}")

    except Exception as exc:
        logger.error(f"Job failed: job_id={job_id} error={str(exc)}")
        job.status = JobStatus.FAILED
        job.error_message = str(exc)
        job.completed_at = timezone.now()
        job.save(update_fields=["status", "error_message", "completed_at"])
        raise self.retry(exc=exc, countdown=2 ** self.request.retries)
