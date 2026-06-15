# Architecture Diagram

```mermaid
flowchart TD
    Client([Client / Browser / Curl]) -->|POST /api/jobs/upload| API[Django REST API]
    Client -->|GET /api/jobs| API
    Client -->|GET /api/jobs/:id/status| API
    Client -->|GET /api/jobs/:id/results| API
    Client -->|GET /health/| API

    API -->|Save CSV file| FS[(Media Storage\n/media/uploads/jobs)]
    API -->|Create Job record| PG[(PostgreSQL)]
    API -->|Queue task| RQ[(Redis Queue)]

    RQ -->|Dequeue task| CW[Celery Worker]

    CW -->|Step 1: Read & Clean CSV| CSV[csv_cleaner.py]
    CW -->|Step 2: Detect anomalies| AD[anomaly_detector.py]
    CW -->|Step 3: Batch classify| GC[gemini_classifier.py]
    CW -->|Step 4: Generate narrative| SG[summary_generator.py]

    GC -->|Gemini API call| GEM[Gemini 1.5 Flash]
    SG -->|Gemini API call| GEM

    CW -->|Bulk insert Transactions| PG
    CW -->|Save JobSummary| PG
    CW -->|Update Job progress/status| PG

    API -->|Query results| PG
```
