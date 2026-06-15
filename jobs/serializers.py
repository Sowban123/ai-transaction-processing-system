from rest_framework import serializers
from .models import Job, Transaction, JobSummary


class JobSerializer(serializers.ModelSerializer):
    class Meta:
        model = Job
        fields = [
            "id",
            "filename",
            "status",
            "progress",
            "row_count_raw",
            "row_count_clean",
            "created_at",
            "completed_at",
            "error_message",
        ]


class TransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaction
        fields = [
            "id",
            "txn_id",
            "date",
            "merchant",
            "amount",
            "currency",
            "status",
            "category",
            "account_id",
            "notes",
            "is_anomaly",
            "anomaly_reason",
            "llm_category",
            "llm_raw_response",
            "llm_failed",
            "created_at",
        ]


class JobSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = JobSummary
        fields = [
            "id",
            "total_spend_inr",
            "total_spend_usd",
            "top_merchants",
            "anomaly_count",
            "narrative",
            "risk_level",
            "created_at",
        ]


class JobStatusSerializer(serializers.ModelSerializer):
    summary = serializers.SerializerMethodField()

    class Meta:
        model = Job
        fields = ["id", "status", "progress", "summary"]

    def get_summary(self, obj):
        if obj.status == "completed":
            try:
                return JobSummarySerializer(obj.summary).data
            except JobSummary.DoesNotExist:
                return None
        return None
