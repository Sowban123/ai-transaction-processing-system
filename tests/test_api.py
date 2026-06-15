import io
import pytest
from django.urls import reverse
from rest_framework.test import APIClient
from jobs.models import Job, JobStatus, Transaction, JobSummary


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def completed_job(db):
    job = Job.objects.create(
        filename="test.csv",
        file_path="/tmp/test.csv",
        status=JobStatus.COMPLETED,
        progress=100,
        row_count_raw=5,
        row_count_clean=5,
    )
    Transaction.objects.create(
        job=job,
        txn_id="T1",
        merchant="Amazon",
        amount="500.00",
        currency="INR",
        status="SUCCESS",
        category="Shopping",
        account_id="ACC001",
    )
    JobSummary.objects.create(
        job=job,
        total_spend_inr="500.00",
        total_spend_usd="0.00",
        top_merchants=["Amazon"],
        anomaly_count=0,
        narrative="Normal spending.",
        risk_level="low",
    )
    return job


@pytest.mark.django_db
def test_health_check(api_client):
    response = api_client.get("/health/")
    assert response.status_code == 200
    assert response.data["status"] == "healthy"


@pytest.mark.django_db
def test_upload_no_file(api_client):
    response = api_client.post("/api/jobs/upload", {}, format="multipart")
    assert response.status_code == 400


@pytest.mark.django_db
def test_upload_non_csv(api_client):
    content = b"not a csv"
    f = io.BytesIO(content)
    f.name = "file.txt"
    response = api_client.post("/api/jobs/upload", {"file": f}, format="multipart")
    assert response.status_code == 400


@pytest.mark.django_db(transaction=True)
def test_upload_valid_csv(api_client, mocker):
    mocker.patch("jobs.tasks.process_transaction_job.delay")

    csv_content = b"txn_id,date,merchant,amount,currency,status,category,account_id,notes\nT1,2024-01-01,Amazon,100,INR,SUCCESS,Shopping,ACC1,\n"
    f = io.BytesIO(csv_content)
    f.name = "test.csv"

    response = api_client.post("/api/jobs/upload", {"file": f}, format="multipart")
    assert response.status_code == 201
    assert "job_id" in response.data
    assert response.data["status"] == "pending"


@pytest.mark.django_db
def test_job_list(api_client, completed_job):
    response = api_client.get("/api/jobs")
    assert response.status_code == 200
    assert response.data["count"] >= 1


@pytest.mark.django_db
def test_job_list_status_filter(api_client, completed_job):
    response = api_client.get("/api/jobs?status=completed")
    assert response.status_code == 200
    for job in response.data["results"]:
        assert job["status"] == "completed"


@pytest.mark.django_db
def test_job_status_endpoint(api_client, completed_job):
    response = api_client.get(f"/api/jobs/{completed_job.id}/status")
    assert response.status_code == 200
    assert response.data["job_id"] == completed_job.id
    assert response.data["status"] == "completed"
    assert response.data["progress"] == 100
    assert "summary" in response.data


@pytest.mark.django_db
def test_job_status_not_found(api_client):
    response = api_client.get("/api/jobs/99999/status")
    assert response.status_code == 404


@pytest.mark.django_db
def test_job_results_endpoint(api_client, completed_job):
    response = api_client.get(f"/api/jobs/{completed_job.id}/results")
    assert response.status_code == 200
    assert "job" in response.data
    assert "summary" in response.data
    assert "transactions" in response.data
    assert "anomalies" in response.data
    assert "category_breakdown" in response.data


@pytest.mark.django_db
def test_job_results_not_completed(api_client, db):
    job = Job.objects.create(
        filename="pending.csv",
        file_path="/tmp/pending.csv",
        status=JobStatus.PENDING,
    )
    response = api_client.get(f"/api/jobs/{job.id}/results")
    assert response.status_code == 400
