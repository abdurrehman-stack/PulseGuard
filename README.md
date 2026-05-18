## Overview

Real-time anomaly detection pipeline for CPU utilization metrics. Detects abnormal behavior using 4 complementary approaches and provides an interactive dashboard, alert logging, and REST API.

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                   TEYZIX CORE System                    │
├─────────────┬───────────────┬────────────────┬──────────┤
│  Ingestion  │   Detectors   │   Alerting     │  Storage │
│             │               │                │          │
│  CSV File   │  Z-Score      │  Log File      │ SQLite / │
│  REST POST  │  Iso. Forest  │  Console Alert │ PostgreSQL│
│  SSE Stream │  LOF          │  (extensible)  │          │
│             │  OC-SVM       │                │          │
├─────────────┴───────────────┴────────────────┴──────────┤
│              FastAPI REST + SSE API                     │
├─────────────────────────────────────────────────────────┤
│              Interactive HTML Dashboard                  │
└─────────────────────────────────────────────────────────┘
```

---

## Dataset

**File:** `data/cpu_utilization_asg_misconfiguration.csv`

| Column | Type | Description |
|--------|------|-------------|
| `timestamp` | datetime | 5-minute interval UTC |
| `value` | float | CPU utilization % |

- **18,050 rows** spanning May 14 – Jul 15, 2014
- Represents CPU under normal operation and ASG misconfiguration spikes
- Mean: ~38.3% | Std: ~15.6% | Max: 100%

**Train/Test Split:** 70/30 chronological (no shuffle — preserves temporal order)

---

## Detectors

| Detector | Library | Type | Description |
|----------|---------|------|-------------|
| Z-Score | numpy | Statistical | Flags points >3σ from training mean |
| Isolation Forest | scikit-learn | ML (unsupervised) | Isolates anomalies via random partitioning |
| Local Outlier Factor | scikit-learn | ML (unsupervised) | Compares local density to neighbors |
| One-Class SVM | PyOD | ML (unsupervised) | Learns normal boundary via hypersphere |

**Ensemble voting:** A point is flagged if ≥2 detectors agree.

---

## Setup

### Requirements
- Python 3.10+
- PostgreSQL (optional; SQLite used by default)

### Install
```bash
pip install -r requirements.txt
```

### Run (dev)
```bash
uvicorn app.main:app --reload --port 8000
```

### Run with PostgreSQL
```bash
export DATABASE_URL="postgresql://user:pass@localhost:5432/teyzix"
uvicorn app.main:app --port 8000
```

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | Health check |
| GET | `/dashboard` | Interactive dashboard |
| GET | `/docs` | Swagger UI |
| POST | `/ingest` | Ingest single metric |
| POST | `/ingest/batch` | Ingest bulk metrics |
| GET | `/stream/start` | SSE real-time stream |
| GET | `/anomalies` | List detected anomalies |
| GET | `/alerts` | Recent alert log |
| GET | `/stats` | Dataset + model stats |
| POST | `/retrain` | Retrain all models |
| GET | `/metrics/recent` | Recent stored metrics |

### Example: Ingest a metric
```bash
curl -X POST http://localhost:8000/ingest \
  -H "Content-Type: application/json" \
  -d '{"timestamp":"2024-01-01T12:00:00","value":95.5,"detector":"all"}'
```

### Example: Stream dataset
```bash
curl http://localhost:8000/stream/start
```

---

## Evaluation

```bash
python evaluate.py
```

Produces per-detector classification reports + saves `evaluation_results.csv`.

Ground truth: top 10% CPU values labeled as anomalous (misconfiguration scenario).

---

## Tests

```bash
pip install pytest
python -m pytest tests/ -v
```

---

## Alerting

Anomalies are logged to `logs/anomaly_alerts.log` in JSON format:

```json
{
  "alert_time": "2026-05-15T10:00:00",
  "metric_timestamp": "2014-06-20T15:30:00",
  "source": "cpu_utilization_asg",
  "value": 98.5,
  "detector": "iforest",
  "score": 0.621,
  "explanation": "Isolation Forest score=0.621. High score means point is easy to isolate..."
}
```

To extend alerting (Slack, email, PagerDuty): edit `app/alerting.py` → `trigger_alert()`.

---

## Bonus: Explainability

Every anomaly includes a natural-language explanation:
- **Z-Score:** reports exact σ deviation from training mean
- **Isolation Forest:** reports isolation score + comparison to mean
- **LOF:** reports local density comparison
- **OC-SVM:** reports distance from learned normal boundary

---

## File Structure

```
teyzix_anomaly/
├── app/
│   ├── main.py          # FastAPI app
│   ├── ingestion.py     # Dataset loader + stream
│   └── alerting.py      # Alert logging
├── db/
│   └── models.py        # SQLAlchemy models
├── models/
│   └── detector.py      # All 4 anomaly detectors
├── static/
│   └── dashboard.html   # Interactive dashboard
├── tests/
│   └── test_detector.py # Unit tests
├── data/
│   └── cpu_utilization_asg_misconfiguration.csv
├── evaluate.py          # Model evaluation script
├── requirements.txt
└── README.md
```

