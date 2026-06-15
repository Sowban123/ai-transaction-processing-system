# AI-Powered Transaction Processing Pipeline

A production-ready Django + Celery backend that ingests dirty financial CSVs, cleans them, detects anomalies, classifies categories using **Gemini 2.5 Flash**, and generates AI narrative summaries — all processed asynchronously via a job queue and retrievable through a polling API.

---
## Known Limitation

The project uses the Gemini 2.5 Flash free tier.

If the daily quota is exceeded, AI classification or narrative generation may temporarily fail.

The pipeline includes retry logic and fallback responses, allowing job processing to complete successfully even when the LLM is unavailable.

## 🚀 Quick Start

```bash
git clone <your-repo-url>
cd ai_txn_pipeline

cp .env.example .env
# edit .env and set GEMINI_API_KEY + SECRET_KEY

docker compose up --build
```

Once the containers are healthy:

```bash
curl http://localhost:8000/health/
# {"status":"healthy"}

curl -X POST http://localhost:8000/api/jobs/upload -F "file=@sample_transactions.csv"
# {"job_id": 1, "status": "pending"}

curl http://localhost:8000/api/jobs/1/status
curl http://localhost:8000/api/jobs/1/results
```

Full setup, environment variables, and endpoint documentation below.

---

## ✨ Features

- **Async CSV ingestion** — upload a dirty transactions CSV and get a `job_id` back immediately; all processing happens in the background via Celery.
- **Multi-step data cleaning** — normalizes mixed date formats (`DD-MM-YYYY`, `YYYY/MM/DD`) to ISO 8601, strips `$`/`₹` symbols from amounts, uppercases status/currency, fills blank categories, and removes exact duplicate rows.
- **Rule-based anomaly detection** — flags statistical outliers (amount > 3× account median) and currency mismatches (USD transactions at domestic-only merchants like Swiggy, Ola, IRCTC).
- **AI category classification** — all uncategorised transactions are batched into a single Gemini 2.5 Flash call to avoid per-row API calls and rate-limit issues.
- **AI narrative summaries** — Gemini 2.5 Flash generates a 2–3 sentence spending narrative plus a `low` / `medium` / `high` risk level based on the cleaned data.
- **Retry with exponential backoff** — Gemini calls retry up to 3 times; on permanent failure, affected rows are marked `llm_failed=True` and the job still completes.
- **Stateless polling API** — job progress (10% → 100%) is persisted in PostgreSQL, so status checks don't depend on Celery task state.
- **Per-category spend breakdown** and **top-3 merchant** reporting in the results endpoint.
- **One-command setup** — `docker compose up --build` starts PostgreSQL, Redis, the Django API, and the Celery worker, running migrations automatically.
- **Swagger / OpenAPI docs** out of the box at `/api/docs/`.
- **Test suite** covering the API, CSV cleaner, and anomaly detector.

---
## System Architecture

![Architecture Diagram](architecture.png.png)

##  Screenshots

> Add screenshots of your running app to a `screenshots/` folder in the repo root, then update the paths below.

| View | Description |
|---|---|
| ![Upload](screenshots/Screenshot%202026-06-15%20162553.png) | Upload form / API call for submitting a new CSV job |
| ![Job Status](screenshots/Screenshot%202026-06-15%20163014.png) | Polling view showing job progress and status |
| ![Results — Transactions](screenshots/Screenshot%202026-06-15%20163230.png) | Cleaned transaction list with anomaly flags |
| ![Results — Summary](screenshots/Screenshot%202026-06-15%20163318.png) | Category breakdown |
| ![Swagger Docs](screenshots/image.png) | top merchants, |

---

##  Tech Stack

| Layer | Technology |
|---|---|
| Backend Framework | Django, Django REST Framework |
| Database | PostgreSQL 16 |
| Task Queue | Celery |
| Message Broker | Redis 7 |
| LLM | Google Gemini 2.5 Flash (free tier) |
| API Docs | drf-spectacular (Swagger UI / OpenAPI schema) |
| Containerisation | Docker, Docker Compose |
| Testing | pytest, pytest-django |
| Data Processing | pandas |

---

## Architecture

```
Client → Django REST API → PostgreSQL
                        → Redis → Celery Worker → csv_cleaner
                                                → anomaly_detector
                                                → gemini_classifier → Gemini 2.5 Flash
                                                → summary_generator → Gemini 2.5 Flash
                                                → PostgreSQL (results)
```

See `ARCHITECTURE.md` for the full Mermaid diagram.

---

## Folder Structure

```
ai_txn_pipeline/
├── core/
│   ├── __init__.py          # Loads Celery app
│   ├── celery.py            # Celery configuration
│   ├── settings.py          # Django settings
│   ├── urls.py              # Root URLs
│   └── wsgi.py
├── jobs/
│   ├── migrations/
│   ├── apps.py
│   ├── health_urls.py       # /health/ endpoint
│   ├── models.py            # Job, Transaction, JobSummary
│   ├── serializers.py
│   ├── tasks.py             # Celery task
│   ├── urls.py
│   └── views.py
├── services/
│   ├── csv_cleaner.py       # Data cleaning pipeline
│   ├── anomaly_detector.py  # Anomaly detection rules
│   ├── gemini_classifier.py # Gemini batch classification
│   ├── summary_generator.py # Gemini narrative generation
│   └── job_processor.py     # Orchestrates all steps
├── tests/
│   ├── conftest.py
│   ├── test_api.py
│   ├── test_csv_cleaner.py
│   └── test_anomaly_detector.py
├── media/uploads/jobs/      # Uploaded CSV files
├── logs/                    # Application logs
├── sample_transactions.csv  # Sample dirty CSV for testing
├── .env.example
├── docker-compose.yml
├── Dockerfile
├── manage.py
├── pytest.ini
├── requirements.txt
└── README.md
```

---

## Environment Variables

| Variable | Description | Default |
|---|---|---|
| DEBUG | Django debug mode | True |
| SECRET_KEY | Django secret key | (required) |
| POSTGRES_DB | Database name | txn_pipeline |
| POSTGRES_USER | DB username | postgres |
| POSTGRES_PASSWORD | DB password | postgres |
| POSTGRES_HOST | DB hostname | postgres |
| POSTGRES_PORT | DB port | 5432 |
| REDIS_URL | Redis connection URL | redis://redis:6379/0 |
| GEMINI_API_KEY | Google Gemini API key | (required) |
| ALLOWED_HOSTS | Comma-separated allowed hosts | localhost,127.0.0.1 |

---

## Docker Setup (Recommended)

### Step 1: Clone the repository

```bash
git clone <your-repo-url>
cd ai_txn_pipeline
```

### Step 2: Create your .env file

```bash
cp .env.example .env
```

Edit `.env` and set your `GEMINI_API_KEY`:

```env
GEMINI_API_KEY=your-actual-gemini-api-key
SECRET_KEY=your-secret-key-min-50-chars
```

### Step 3: Start all services

```bash
docker compose up --build
```

This starts:
- **postgres** — PostgreSQL 16
- **redis** — Redis 7
- **web** — Django API on port 8000 (runs migrations automatically)
- **celery** — Celery worker

### Step 4: Verify it's running

```bash
curl http://localhost:8000/health/

```

---

## API Documentation

### Swagger UI

```
http://localhost:8000/api/docs/
```

### OpenAPI Schema

```
http://localhost:8000/api/schema/
```

---

## API Endpoints

### 1. Upload CSV

```bash
curl -X POST http://localhost:8000/api/jobs/upload \
  -F "file=@sample_transactions.csv"
```

Response:
```json
{"job_id": 1, "status": "pending"}
```

---

### 2. List Jobs

```bash
curl http://localhost:8000/api/jobs
curl "http://localhost:8000/api/jobs?status=completed"
curl "http://localhost:8000/api/jobs?status=pending"
```

---

### 3. Poll Job Status

```bash
curl http://localhost:8000/api/jobs/1/status
```

Response (processing):
```json
{"job_id": 1, "status": "processing", "progress": 60}
```

Response (completed):
```json
{
  "job_id": 1,
  "status": "completed",
  "progress": 100,
  "summary": {
    "total_spend_inr": "10000.00",
    "total_spend_usd": "2000.00",
    "top_merchants": ["Amazon", "Swiggy", "IRCTC"],
    "anomaly_count": 2,
    "narrative": "...",
    "risk_level": "medium"
  }
}
```

---

### 4. Get Full Results

```bash
curl http://localhost:8000/api/jobs/1/results
```

Response:
```json
{
  "job": {...},
  "summary": {...},
  "transactions": [...],
  "anomalies": [...],
  "category_breakdown": {
    "Food": 470.0,
    "Shopping": 2000.0,
    "Uncategorised": 5000.0
  }
}
```

---

### 5. Health Check

```bash
curl http://localhost:8000/health/
```

---

## Testing Commands

### Run all tests inside Docker

```bash
docker compose exec web pytest tests/ -v
```

### Run specific test files

```bash
docker compose exec web pytest tests/test_csv_cleaner.py -v
docker compose exec web pytest tests/test_anomaly_detector.py -v
docker compose exec web pytest tests/test_api.py -v
```

### Run locally (requires local PostgreSQL + Redis)

```bash
pip install -r requirements.txt
cp .env.example .env   # edit .env with local DB settings
python manage.py migrate
pytest tests/ -v
```

---

## Processing Pipeline

| Step | Progress | Description |
|---|---|---|
| 1 | 10% | Clean CSV: parse dates, strip $, normalize currency/status, deduplicate |
| 2 | 30% | Detect anomalies: statistical outlier (3× median) + domestic merchant USD |
| 3 | 60% | Gemini 2.5 Flash batch classify blank categories |
| 4 | 80% | Save all transactions to PostgreSQL |
| 5 | 100% | Generate Gemini 2.5 Flash narrative summary + risk level |

---

## Architecture Decisions

- **Services layer**: All business logic lives in `services/`, not in views or tasks.
- **Batch Gemini calls**: All uncategorised transactions are classified in ONE API call to avoid per-row rate limits.
- **Retry with exponential backoff**: 3 retries with 2ˢ delay; on permanent failure, rows are marked `llm_failed=True` — the job continues.
- **Bulk DB insert**: Uses `bulk_create(batch_size=500)` for efficient PostgreSQL writes.
- **Progress tracking**: Job progress stored in DB so polling API is stateless.

---

## Scaling Discussion

- **Celery**: Increase `--concurrency` or add more Celery worker containers.
- **Database**: Add read replicas for results queries; add indexes on `job_id`, `is_anomaly`.
- **Gemini rate limits**: Implement token-bucket throttling or chunked batch calls for very large CSVs.
- **Large files**: Stream CSV in chunks instead of loading fully into memory.
- **Storage**: Replace local media storage with S3/GCS for multi-instance deployments.

---

## Future Improvements

- JWT authentication for API endpoints
- Webhook callbacks when job completes
- CSV validation schema (column presence check)
- Currency conversion (INR ↔ USD) for unified totals
- Admin dashboard for job monitoring
- Celery Flower for task queue monitoring
- Rate limiting on upload endpoint
