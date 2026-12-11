# BioVeris

Biology simulated. Science verified.

## Overview

BioVeris is an AI-assisted biological simulation platform that uses published
scientific models, reproducible numerical simulations (SBML +
Tellurium/libRoadRunner), citation-backed AI explanations, and monitored
execution. The platform simulates biological systems and provides
explainable results verified against scientific references.

**All 16 development tasks complete.** Batches 1–8: biological model
registry, SBML simulation, FastAPI REST API, job queue management, Docker
deployment, AI explanation engine, E2E integration, and final
professionalization.

## Features

- **SBML model simulation** — Load and run biological models via
  Tellurium/RoadRunner. Michaelis-Menten kinetics (mm_ktn) shipped with
  PUBLIC_DOMAIN licence (Hucka et al., Bioinformatics 2003).
- **FastAPI REST API** — All simulation operations under `/api/v1`
  prefix: submit, status, results, explanation, replay, dashboard.
- **Job queue** — Redis/Celery with local threading fallback (Windows-
  compatible). Deterministic replay with hash-based verification.
- **Prometheus metrics & Grafana dashboard** — 7-panel monitoring
  including simulation count, task age, and worker status.
- **AI explanation engine** — Template-based, citation-backed, no
  mandatory paid LLM. Optional OpenRouter/OpenAI integration via
  environment variables.
- **Replay verification** — Config hash vs. output hash comparison with
  per-species tolerance checks. Status: "verified" when outputs match.
- **Docker deployment** — Single-container image with uvicorn, pinned
  dependencies, and Render-compatible PORT variable.
- **CORS** — Restricted to localhost:3000 and 127.0.0.1:3000/5173 for
  frontend development; configurable via CORS_ALLOW_ALL env var.
- **Health checks** — `/health` endpoint for orchestration.

## Technology Stack

- **Frontend** — React + TypeScript + Tailwind CSS (separate project)
- **Backend** — FastAPI (Python 3.11), SBML + Tellurium/libRoadRunner
- **Job Processing** — Redis + Celery (with local threading fallback)
- **Database** — PostgreSQL + SQLAlchemy (local SQLite for development)
- **Monitoring** — Prometheus + Grafana
- **Containerisation** — Docker (python:3.11-slim)
- **AI Explanation** — Template-based with optional OpenAI-compatible LLM
  (OpenRouter or OpenAI provider; environment-variable-driven)

## Installation

### Local Development

```bash
# Clone the repository
git clone https://github.com/SwastikShaw26/BioVeris.git
cd BioVeris

# Create a Python 3.11 environment (recommended)
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run development server
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

### Docker

```bash
docker build -t bioveris .
docker run -p 8000:8000 -e PORT=8000 bioveris
```

### Render

```bash
# Set PORT environment variable (Render sets this automatically)
# Other required vars: DEBUG=False, ENVIRONMENT=production,
# CORS_ALLOW_ALL=False, BIOVERIS_WORKER_CONCURRENCY=1
```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/simulations` | Submit a new simulation run |
| `GET` | `/api/v1/simulations/{run_id}` | Get run status and results |
| `POST` | `/api/v1/simulations/{run_id}/explain` | Generate AI explanation |
| `POST` | `/api/v1/simulations/{run_id}/replay` | Verify reproducibility |
| `GET` | `/api/v1/simulations/{run_id}/status` | Check run status |
| `GET` | `/health` | Health check |
| `GET` | `/metrics` | Prometheus metrics |
| `GET` | `/dashboard` | Grafana dashboard JSON |

## Scientific Limitations

- Models are for research purposes only; no clinical validation or
  patient-specific predictions are claimed.
- Numerical results are deterministic given the same SBML model and
  parameter values; stochastic models are not supported.
- AI explanations are citation-backed but not a substitute for experimental
  validation.
- Model `mm_ktn` is PUBLIC_DOMAIN (Hucka et al., Bioinformatics 2003,
  DOI 10.1093/bioinformatics/btq014). No other clinical or proprietary
  models are included.
- Maximum simulation concurrency is limited by `BIOVERIS_WORKER_CONCURRENCY`
  environment variable; default is 5 (development) or 1 (production/single-worker).

## Licensing

- **Source code** — See LICENSE file distributed with this project.
- **SBML model `minimal_sbml.xml`** — PUBLIC_DOMAIN; Hucka et al.,
  Bioinformatics 2003, DOI 10.1093/bioinformatics/btq014.
- **AI explanation templates** — Research-use disclaimer applies; no
  clinical claims or performance metrics are fabricated.
- **Third-party resources** — See THIRD_PARTY_NOTICES.md for additional
  licences and attributions.

## Repository Structure

```
BioVeris/
  backend/          # FastAPI application (Python 3.11)
  ai_explainer/     # AI explanation module (template + optional LLM)
  Dockerfile        # Container definition
  requirements.txt  # Pinned dependencies
  .gitignore        # Exclusion rules
  .dockerignore     # Docker build exclusion rules
  README.md         # This file
  LICENSE           # Project licence
  docker-compose.yml  # Local development orchestration
  PHASE_*_REPORT.md # Batch completion reports
```

## Contact

- GitHub: https://github.com/SwastikShaw26/BioVeris
- Repository: `develop` branch; releases tagged `v<major>.<minor>.<patch>`