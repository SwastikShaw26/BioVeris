# BioVeris Architecture Documentation

## System Architecture

### High-Level Architecture

```
User → Frontend (React + TypeScript + Tailwind CSS) → FastAPI (Python) → 
Job Queue (Redis + Celery) → Simulation Worker (libRoadRunner/SBML) → 
Biological Model → Results Storage (PostgreSQL) → AI Explanation → User Report
```

### Component Diagram

1. **Frontend** (React)
   - Landing page and dashboard
   - Simulation configuration interface
   - Parameter controls
   - Graphs and results visualization (Recharts)
   - History and report interface
   - Responsive design for all device sizes

2. **Backend** (FastAPI)
   - REST API endpoints
   - Job queue management
   - Authentication and authorization
   - Simulation orchestration
   - Input validation and sanitization

3. **Simulation Engine** (SBML + Tellurium/libRoadRunner)
   - Biological model definitions
   - Numerical simulation execution
   - Deterministic result generation
   - Model versioning and provenance

4. **Job Processing** (Redis + Celery)
   - Asynchronous task queue
   - Worker processes
   - Retry and failure recovery
   - Heartbeat monitoring

5. **Database** (PostgreSQL)
   - Persistent storage of simulations
   - Model metadata and citations
   - Results and explanation history
   - User and session data

6. **Monitoring** (Prometheus + Grafana)
   - Metrics collection
   - Dashboard and alerting
   - Performance tracking
   - Failure detection

7. **Deployment** (Docker)
   - Containerized services
   - docker-compose orchestration
   - CI/CD pipelines (GitHub Actions)
   - Production-ready images

### Data Flow

```
User Input
  ↓
Frontend collects simulation parameters
  ↓
POST /api/v1/simulations/ (FastAPI)
  ↓
Job enqueued to Redis (Celery)
  ↓
Worker dequeues task
  ↓
Load SBML model via libRoadRunner
  ↓
Execute numerical simulation
  ↓
Capture results (concentrations over time)
  ↓
Store results in PostgreSQL
  ↓
Return simulation ID to user
  ↓
User polls or receives webhook
  ↓
Frontend fetches results via GET /api/v1/simulations/{id}
  ↓
Render graphs via Recharts
  ↓
User requests AI explanation
  ↓
POST /api/v1/explain/{simulation_id}
  ↓
AI service generates citation-backed explanation
  ↓
Store explanation in PostgreSQL
  ↓
Render report interface
```

### API Contracts (Preliminary)

#### Simulation Endpoints
- `POST /api/v1/simulations/` — Create new simulation job
- `GET /api/v1/simulations/{id}` — Get simulation status and results
- `GET /api/v1/simulations/` — List user's simulations
- `POST /api/v1/explain/{id}` — Request AI explanation

#### Model Endpoints
- `GET /api/v1/models/` — List available SBML models
- `GET /api/v1/models/{id}` — Get model metadata and SBML content

#### Authentication (Pending)
- `POST /api/v1/auth/token` — OAuth2 token exchange
- `GET /api/v1/auth/me` — Current user info

### Simulation Execution Lifecycle

1. **Request**: User submits simulation configuration via frontend
2. **Validation**: Backend validates SBML model and parameters
3. **Queue**: Job enqueued to Redis Celery with model ID and parameters
4. **Worker**: Celery worker picks up task, loads SBML, executes via libRoadRunner
5. **Compute**: Numerical simulation runs deterministically
6. **Store**: Results persisted to PostgreSQL with simulation metadata
7. **Response**: Simulation ID returned; user can poll or wait for webhook
8. **Explain**: User requests AI explanation; verified results + citations generated
9. **Report**: Full report rendered and displayed in frontend

### Reproducibility and Model Versioning

- Each simulation job stores: SBML model version, SBML level/core, parameter values, random seed (if applicable), timestamp
- Deterministic replay: Given same model version and inputs, output must be identical
- Model catalogue: Curated list of verified SBML models with citations
- Version tracking: Each model version tagged; changes require new model entry
- SBML validation: All models validated against Level 3 Version 1 Core profile

### Failure Handling and Monitoring

- **Worker heartbeat loss**: Alert via Prometheus + Grafana; automatic restart
- **Simulation failure**: Persist error in database; retry with exponential backoff
- **Timeout**: Cancel job after configurable duration; store timeout status
- **Database corruption**: Regular backups; Alembic migration safety checks
- **SBML parse failure**: Return validation error to user; do not proceed with invalid model
- **AI explanation failure**: Fallback to raw result display; log error for review

### Security Boundaries

- **API Gateway**: CORS restricted to known origins; rate limiting on all endpoints
- **Authentication**: Token-based; credentials never in logs or source
- **Input Validation**: All user inputs validated against SBML and parameter constraints
- **Database Access**: Parameterized queries; ORM (SQLAlchemy) prevents injection
- **Job Queue**: Jobs validated before execution; no arbitrary code execution
- **Secrets Management**: All secrets via environment variables; .env.example placeholders only
- **Docker Surface**: Minimal surface area; non-root users; regular image scanning

### Development Roadmap

See ROADMAP.md for phased development plan with priority weights:
- Design: 25%
- Build: 30%
- Operate: 30%
- Innovation, Value and Demo: 15%

### Preliminary Technology Stack

- **Frontend**: React, TypeScript, Tailwind CSS, Recharts
- **Backend**: Python, FastAPI
- **Simulation Engine**: SBML, Tellurium/libRoadRunner
- **Job Processing**: Redis, Celery
- **Database**: PostgreSQL
- **Monitoring**: Prometheus, Grafana
- **Deployment**: Docker
- **CI/CD**: GitHub Actions
- **Testing**: Pytest, Locust