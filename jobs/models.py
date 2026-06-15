from django.db import models


class JobStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    PROCESSING = "processing", "Processing"
    COMPLETED = "completed", "Completed"
    FAILED = "failed", "Failed"


class Job(models.Model):
    filename = models.CharField(max_length=255)
    file_path = models.CharField(max_length=512)
    status = models.CharField(max_length=20, choices=JobStatus.choices, default=JobStatus.PENDING)
    progress = models.IntegerField(default=0)
    row_count_raw = models.IntegerField(default=0)
    row_count_clean = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(blank=True, null=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Job #{self.id} - {self.filename} [{self.status}]"


class Transaction(models.Model):
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="transactions")

    txn_id = models.CharField(max_length=100, blank=True)
    date = models.DateField(null=True, blank=True)
    merchant = models.CharField(max_length=255, blank=True)
    amount = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=10, blank=True)
    status = models.CharField(max_length=50, blank=True)
    category = models.CharField(max_length=100, blank=True)
    account_id = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)

    is_anomaly = models.BooleanField(default=False)
    anomaly_reason = models.TextField(blank=True, null=True)

    llm_category = models.CharField(max_length=100, blank=True, null=True)
    llm_raw_response = models.TextField(blank=True, null=True)
    llm_failed = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"Transaction {self.txn_id} - {self.merchant} [{self.amount} {self.currency}]"


class JobSummary(models.Model):
    job = models.OneToOneField(Job, on_delete=models.CASCADE, related_name="summary")

    total_spend_inr = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    total_spend_usd = models.DecimalField(max_digits=18, decimal_places=2, default=0)

    top_merchants = models.JSONField(default=list)

    anomaly_count = models.IntegerField(default=0)

    narrative = models.TextField(blank=True)
    risk_level = models.CharField(max_length=20, default="low")

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Summary for Job #{self.job_id}"
