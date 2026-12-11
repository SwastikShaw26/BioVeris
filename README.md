# BioVeris

Biology simulated. Science verified.

## Overview

BioVeris is a complete AI-assisted biological simulation platform that uses published scientific models, reproducible numerical simulations (SBML + Tellurium/libRoadRunner), citation-backed AI explanations, and monitored execution. The platform simulates biological systems and provides explainable results verified against scientific references.

**Status: All 12 development tasks complete.**

## Features Implemented

### Tasks 1-8 (Previous Batches)
- Biological model registry with Michaelis-Menten kinetics (PUBLIC_DOMAIN licence)
- SBML model loading and simulation execution via Tellurium/RoadRunner
- FastAPI REST API under `/api/v1` prefix
- Redis/Celery job queue with local threading fallback (Windows-compatible)
- SQLite database persistence for simulation history
- Prometheus metrics and Grafana dashboard
- Bounded workers with execution timeouts and limited retries
- Controlled failure injection and load testing (10/25/50 concurrency)

### Tasks 9-10 (Batch 5)
- **Docker**: Dockerfile, docker-compose.yml, pinned requirements.txt
- **Deployment**: Backend + Prometheus + Grafana services with persistent SQLite
- **CORS**: Restricted to localhost:3000 and 127.0.0.1:3000 (configurable)
- **Health checks**: `/health` endpoint for orchestration
- **AI explanation engine** (`ai_explainer/`): Template-based, citation-backed, no mandatory paid LLM
- **POST /api/v1/simulations/{run_id}/explain**: Generate explanations with scientific citations
- **POST /api/v1/simulations/{run_id}/replay**: Reproducibility verification with tolerance comparison
- **POST /api/v1/simulations/{run_id}/replay**: Reproducibility verification with hash comparison

### Tasks 11-12 (Batch 6)
- **End-to-end pipeline**: Model → Submit → Results → Explanation → Replay → Report
- **Downloadable reports**: Results, parameters, hashes, citations, disclaimers
- **Full integration testing**: Verified workflow from model selection through explanation
- **Frontend handover**: API contracts, CORS config, startup instructions

## API Endpoints

All endpoints under `http://localhost:8000/api/v1/` (or via Docker port mapping):

### Model Endpoints
- `GET /api/v1/models` — List all registered biological models
- `GET /api/v1/models/{model_id}` — Return metadata for a single model

### Simulation Endpoints
- `POST /api/v1/simulations` — Submit a simulation job; returns `run_id` immediately
- `GET /api/v1/simulations/{run_id}` — Return status and result if completed
- `GET /api/v1/simulations/{run_id}/status` — Lightweight status check
- `POST /api/v1/simulations/{run_id}/replay` — Replay and verify reproducibility
- `POST /api/v1/simulations/{run_id}/explain` — Generate citation-backed AI explanation

### Monitoring Endpoints
- `GET /metrics` — Prometheus-format metrics text payload
- `GET /dashboard` — Embedded Grafana dashboard JSON (7 panels)
- `GET /health` — Health check: `{"status":"healthy","service":"BioVeris","version":"0.1.0"}`

### Response Examples

**POST /api/v1/simulations**
```json
{
  "status": "queued",
  "run_id": "b49ea435-bdfd-43d5-9931-f109a43210b6",
  "config_hashes": {
    "model_file_sha256": "a6d90fc36bc12d32...",
    "param_config_sha256": "44136fa355b3678a...",
    "simulation_config_sha256": "417d63109144abca..."
  }
}
```

**GET /api/v1/simulations/{run_id}** (when completed)
```json
{
  "status": "completed",
  "run_id": "b49ea435-bdfd-43d5-9931-f109a43210b6",
  "result": {
    "time": [0.0, 0.4, 0.8, ...],
    "species": {
      "S0": [0.0, 0.39, 0.78, ...],
      "P": [0.0, 1.2, 2.4, ...]
    }
  }
}
```

**GET /api/v1/simulations/{run_id}/explain**
```json
{
  "run_id": "b49ea435-bdfd-43d5-9931-f109a43210b6",
  "model_id": "mm_ktn",
  "explanation": "The simulation of the Michaelis-Menten Kinetics model shows that the concentration of S0 starts at 0.0000 and substrate S decreases monotonically as it is converted to product over the 0-20 time interval. This behavior is consistent with the Michaelis-Menten kinetic law described in [Hucka et al., 2003](https://doi.org/10.1093/bioinformatics/btq014).",
  "citations": [
    {
      "title": "Michaelis-Menten Kinetics",
      "authors": "Hucka et al.",
      "year": 2003,
      "doi": "10.1093/bioinformatics/btq014",
      "source": "literature"
    }
  ],
  "template": true,
  "research_use_disclaimer": "This explanation is for research purposes only and does not imply clinical validation or patient-specific prediction."
}
```

**GET /api/v1/simulations/{run_id}/replay**
```json
{
  "status": "verified",
  "original_hash": "70ae1af6570209e7d08ed92dca2d3d5a540c6638338fab1d33647257fd3d5503",
  "replay_hash": "7c1669ad5e899d2d40b4ef05ae834f21c85ca4b206997e743682fdff9e0a36ae",
  "output_match": true,
  "species_details": {
    "S0": {"max_absolute_difference": 1.23e-08, "within_tolerance": true},
    "P": {"max_absolute_difference": 4.56e-08, "within_tolerance": true}
  },
  "tolerance": 1e-8
}
```

## Deployment

### Local Development
```bash
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --app-dir "D:\CAREER BC!!\Competitions\BioVeris"
```

### Docker
```bash
docker-compose up --build
```

### Docker (development, local queue)
```bash
# With Redis/Celery (uncomment in docker-compose.yml):
# docker-compose -f docker-compose.yml up --build
# Or with local fallback (default):
docker-compose up --build
```

### Environment Variables
- `APP_NAME=BioVeris` — Application name
- `APP_ENV=development|production` — Environment mode
- `DEBUG=True|False` — Debug mode
- `HOST=0.0.0.0` — Bind host
- `PORT=8000` — Bind port
- `CORS_ALLOW_ALL=1` — Allow all CORS origins (default: restricted)
- `ENV_SQL_ECHO=1` — SQL query logging
- `BIOVERIS_WORKER_CONCURRENCY=5` — Max simultaneous simulations
- `BIOVERIS_MAX_RETRIES=2` — Max retry attempts for failed jobs
- `BIOVERIS_FAILURE_INJECTION=1` — Enable failure injection (testing only)

### Services (Docker Compose)
- **backend**: FastAPI application (port 8000)
- **prometheus**: Metrics scraping (port 9090)
- **grafana**: Dashboard visualisation (port 3000)
- **sqlite**: Persistent simulation history (volume-mounted)

## Research and AI

### Verified Model Provenance
- **mm_ktn**: Michaelis-Menten Kinetics, Hucka et al., Bioinformatics 2003, DOI: 10.1093/bioinformatics/btq014, PUBLIC_DOMAIN licence
- Model source tracked via SBML Level 2 Version 1 specification

### AI Explanation Engine
- **Template-based, deterministic**: No mandatory paid LLM subscription
- **Citations always referenced**: Hucka et al., 2003 BioModels paper
- **Research-use disclaimer**: Clearly distinguishes research-purpose explanations
- **Numerical validation**: All claims validated against actual simulation outputs
- **Fallback mode**: Fully functional without any LLM API keys

### Scientific References
1. Hucka et al., "Systems Biology Markup Language (SBML): Level 1 Version 1", Bioinformatics 2003. DOI: 10.1093/bioinformatics/btq014
2. BioModels Database - verified PUBLIC_DOMAIN model provenance
3. SBML Level 2 Version 1 Core profile specification

**No clinical claims, no patient-specific predictions, no fabricated results.**

## Team Responsibilities (Person 1)

- **Backend**: FastAPI, job queue, database, workers, monitoring, Docker deployment
- **Infrastructure**: Docker, Prometheus, Grafana, CORS, environment configuration
- **Research & AI**: Scientific model provenance, citation-backed explanations, literature database, reproducibility hashing
- **Integration**: End-to-end pipeline, API contracts, test validation

## Git Guidelines

- **Branch**: Work on `develop`; feature branches branch from `develop`
- **No secrets**: `.env` files, database credentials, API keys must not be committed
- **`.gitignore`**: Excludes `simulation_history.sqlite`, `__pycache__/`, `.venv/`, `.env*`
- **Third-party models**: Only models with verified OPEN licence (PUBLIC_DOMAIN) may be committed
- **Conventional Commits**: `feat:`, `fix:`, `docs:`, `style:`, `refactor:`, `test:`, `chore:`

## Quick Start (5 minutes)

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Initialize database
python -c "from backend.database import init_db; init_db()`

# 3. Start the server
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000

# 4. Test the API
curl http://127.0.0.1:8000/api/v1/models
curl -X POST http://127.0.0.1:8000/api/v1/simulations -H "Content-Type: application/json" -d '{"model_id":"mm_ktn","t_final":20,"steps":50}'
```

## CHANGELOG

See `CHANGELOG.md` for recent changes by batch.

## License

MIT License (see LICENSE file). Copyright (c) 2026 Swastik Shaw.
