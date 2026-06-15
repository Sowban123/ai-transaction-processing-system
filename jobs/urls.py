from django.urls import path

from .views import (
    JobUploadView,
    JobListView,
    JobStatusView,
    JobResultsView,
    upload_page,
    jobs_page,
    results_page,
)

urlpatterns = [
    path("", upload_page, name="upload_page"),
    path("jobs-ui/", jobs_page, name="jobs_page"),
    path("results-ui/<int:job_id>/", results_page, name="results_page"),
    path("jobs/upload", JobUploadView.as_view(), name="job-upload"),
    path("jobs", JobListView.as_view(), name="job-list"),
    path("jobs/<int:job_id>/status", JobStatusView.as_view(), name="job-status"),
    path("jobs/<int:job_id>/results", JobResultsView.as_view(), name="job-results"),
]