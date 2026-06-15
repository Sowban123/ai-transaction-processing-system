import logging
import os

from django.conf import settings
from django.utils import timezone

from rest_framework import serializers, status
from rest_framework.pagination import PageNumberPagination
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response
from rest_framework.views import APIView

from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.openapi import AutoSchema

from .models import Job, JobStatus, Transaction, JobSummary
from .serializers import (
    JobSerializer,
    TransactionSerializer,
    JobSummarySerializer,
    JobStatusSerializer,
)
from .tasks import process_transaction_job

logger = logging.getLogger("jobs")
from django.shortcuts import render


def upload_page(request):
    return render(request, "upload.html")


def jobs_page(request):
    return render(request, "jobs.html")


def results_page(request, job_id):
    return render(request, "results.html", {"job_id": job_id})


class CsvUploadSerializer(serializers.Serializer):
    file = serializers.FileField(
        help_text="CSV file containing transaction data (.csv only). "
                  "Required columns: txn_id, date, merchant, amount, "
                  "currency, status, category, account_id, notes"
    )

    class Meta:

        ref_name = "CsvUpload"



class JobUploadView(APIView):
    parser_classes = [MultiPartParser, FormParser]

    @extend_schema(
        summary="Upload CSV file for processing",
        description=(
            "Upload a dirty financial transactions CSV file. "
            "The file is saved, a Job record is created, and async "
            "processing is queued via Celery. "
            "Poll `/api/jobs/{job_id}/status` to track progress."
        ),

        request={
            "multipart/form-data": {
                "type": "object",
                "properties": {
                    "file": {
                        "type": "string",
                        "format": "binary",
                        "description": "CSV file to upload (.csv only)",
                    }
                },
                "required": ["file"],
            }
        },
        responses={
            201: {
                "type": "object",
                "properties": {
                    "job_id": {"type": "integer", "example": 1},
                    "status": {"type": "string", "example": "pending"},
                },
            },
            400: {
                "type": "object",
                "properties": {
                    "error": {"type": "string", "example": "Only CSV files are allowed."}
                },
            },
        },
    )
    def post(self, request):

        if "file" not in request.FILES:
            return Response(
                {"error": "No file provided."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        uploaded_file = request.FILES["file"]

        if not uploaded_file.name.lower().endswith(".csv"):
            return Response(
                {"error": "Only CSV files are allowed."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            content_start = uploaded_file.read(512)
            uploaded_file.seek(0)
            content_start.decode("utf-8")
        except Exception:
            return Response(
                {"error": "Invalid CSV file encoding."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        upload_dir = os.path.join(settings.MEDIA_ROOT, "uploads", "jobs")
        os.makedirs(upload_dir, exist_ok=True)

        timestamp = timezone.now().strftime("%Y%m%d_%H%M%S_%f")
        safe_name = f"{timestamp}_{uploaded_file.name}"
        file_path = os.path.join(upload_dir, safe_name)

        with open(file_path, "wb") as f:
            for chunk in uploaded_file.chunks():
                f.write(chunk)

        job = Job.objects.create(
            filename=uploaded_file.name,
            file_path=file_path,
            status=JobStatus.PENDING,
        )

        process_transaction_job.delay(job.id)

        logger.info(f"Job created: job_id={job.id} filename={job.filename}")

        return Response(
            {"job_id": job.id, "status": job.status},
            status=status.HTTP_201_CREATED,
        )


class JobListView(APIView):

    @extend_schema(
        summary="List all jobs",
        parameters=[
            OpenApiParameter(
                "status",
                str,
                description="Filter by job status: pending | processing | completed | failed",
            )
        ],
        responses={200: JobSerializer(many=True)},
    )
    def get(self, request):

        qs = Job.objects.all()

        status_filter = request.query_params.get("status")
        if status_filter:
            qs = qs.filter(status=status_filter.lower())

        paginator = PageNumberPagination()
        paginator.page_size = 20

        page = paginator.paginate_queryset(qs, request)
        serializer = JobSerializer(page, many=True)

        return paginator.get_paginated_response(serializer.data)



class JobStatusView(APIView):

    @extend_schema(
        summary="Get job status and progress",
        responses={200: JobStatusSerializer},
    )
    def get(self, request, job_id):

        try:
            job = Job.objects.get(id=job_id)
        except Job.DoesNotExist:
            return Response(
                {"error": "Job not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        data = {
            "job_id": job.id,
            "status": job.status,
            "progress": job.progress,
        }

        if job.status == JobStatus.COMPLETED:
            try:
                summary = job.summary
                data["summary"] = JobSummarySerializer(summary).data
            except JobSummary.DoesNotExist:
                data["summary"] = {}

        return Response(data)




class JobResultsView(APIView):

    @extend_schema(
        summary="Get full job results including transactions, anomalies and summary",
        responses={200: {"type": "object"}},
    )
    def get(self, request, job_id):

        try:
            job = Job.objects.get(id=job_id)
        except Job.DoesNotExist:
            return Response(
                {"error": "Job not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if job.status != JobStatus.COMPLETED:
            return Response(
                {"error": f"Job is not completed yet. Current status: {job.status}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        transactions = Transaction.objects.filter(job=job)
        anomalies = transactions.filter(is_anomaly=True)

        category_breakdown = {}
        for txn in transactions:
            category = txn.llm_category or txn.category or "Uncategorised"
            amount = float(txn.amount or 0)
            category_breakdown[category] = category_breakdown.get(category, 0) + amount

        try:
            summary = job.summary
            summary_data = JobSummarySerializer(summary).data
        except JobSummary.DoesNotExist:
            summary_data = {}

        return Response(
            {
                "job": JobSerializer(job).data,
                "summary": summary_data,
                "transactions": TransactionSerializer(transactions, many=True).data,
                "anomalies": TransactionSerializer(anomalies, many=True).data,
                "category_breakdown": category_breakdown,
            }
        )