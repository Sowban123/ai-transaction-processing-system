import logging
from django.utils import timezone

from jobs.models import Job, JobStatus, Transaction, JobSummary
from services.csv_cleaner import clean_csv
from services.anomaly_detector import detect_anomalies
from services.gemini_classifier import classify_categories
from services.summary_generator import generate_summary

logger = logging.getLogger("jobs")


class JobProcessor:
    def __init__(self, job: Job):
        self.job = job

    def _update_progress(self, progress: int):
        self.job.progress = progress
        self.job.save(update_fields=["progress"])
        logger.debug(f"Job #{self.job.id} progress: {progress}%")

    def run(self):
        job = self.job
        logger.info(f"Job started: job_id={job.id}")

        try:
        
            self._update_progress(10)
            rows, raw_count, clean_count = clean_csv(job.file_path)
            job.row_count_raw = raw_count
            job.row_count_clean = clean_count
            job.save(update_fields=["row_count_raw", "row_count_clean"])
            logger.info(f"Job #{job.id} - CSV cleaned: {clean_count} rows")

           
            self._update_progress(30)
            rows = detect_anomalies(rows)
            logger.info(f"Job #{job.id} - Anomaly detection complete")

         
            self._update_progress(60)
            rows = classify_categories(rows)
            logger.info(f"Job #{job.id} - Category classification complete")

         
            self._update_progress(80)
            transaction_objs = []
            for row in rows:
                transaction_objs.append(
                    Transaction(
                        job=job,
                        txn_id=row.get("txn_id", ""),
                        date=row.get("date"),
                        merchant=row.get("merchant", ""),
                        amount=row.get("amount"),
                        currency=row.get("currency", ""),
                        status=row.get("status", ""),
                        category=row.get("category", ""),
                        account_id=row.get("account_id", ""),
                        notes=row.get("notes", ""),
                        is_anomaly=row.get("is_anomaly", False),
                        anomaly_reason=row.get("anomaly_reason"),
                        llm_category=row.get("llm_category"),
                        llm_raw_response=row.get("llm_raw_response"),
                        llm_failed=row.get("llm_failed", False),
                    )
                )

            Transaction.objects.bulk_create(transaction_objs, batch_size=500)
            logger.info(f"Job #{job.id} - {len(transaction_objs)} transactions saved")

            summary_data = generate_summary(rows)
            JobSummary.objects.create(
                job=job,
                total_spend_inr=summary_data["total_spend_inr"],
                total_spend_usd=summary_data["total_spend_usd"],
                top_merchants=summary_data["top_merchants"],
                anomaly_count=summary_data["anomaly_count"],
                narrative=summary_data["narrative"],
                risk_level=summary_data["risk_level"],
            )
            logger.info(f"Job #{job.id} - Summary generated")

            job.status = JobStatus.COMPLETED
            job.progress = 100
            job.completed_at = timezone.now()
            job.save(update_fields=["status", "progress", "completed_at"])
            logger.info(f"Job completed: job_id={job.id}")

        except Exception as exc:
            logger.error(f"Job failed: job_id={job.id} error={str(exc)}", exc_info=True)
            job.status = JobStatus.FAILED
            job.error_message = str(exc)
            job.completed_at = timezone.now()
            job.save(update_fields=["status", "error_message", "completed_at"])
            raise
