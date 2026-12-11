# Technical Lead Assignment — Swastik

## Scope
Foundational and difficult components of the BioVeris platform. This role owns the system architecture, simulation engine, backend APIs, database, job queues and workers, infrastructure, monitoring, reproducibility, failure recovery, security, and deployment integration.

## Responsibilities

### System Architecture
- Define the overall system architecture and component interactions
- Establish API contracts and data flow diagrams
- Define technology stack choices (pending compatibility verification)
- Ensure scalability and extensibility for future features

### Simulation Engine
- SBML model integration with Tellurium/libRoadRunner
- Numerical simulation execution and result capture
- Deterministic replay and reproducibility guarantees
- Model versioning and provenance tracking

### Backend and APIs
- FastAPI-based REST API development
- Job queue management (Redis + Celery)
- Authentication and authorization
- Simulation orchestration pipeline

### Database
- PostgreSQL schema design
- Migration strategy (Alembic)
- Data models for simulations, models, results, citations
- Query optimization and data integrity

### Job Queues and Workers
- Celery task queue configuration
- Worker reliability and retry policies
- Failed job persistence and replay
- Heartbeat monitoring and alerting

### Infrastructure
- Docker containerization for all services
- Service orchestration (docker-compose)
- Environment configuration and .env management
- Deployment pipelines and scripts

### Monitoring
- Prometheus metrics collection
- Grafana dashboard creation
- Alerting policies for failures and performance
- Health check endpoints

### Reproducibility and Model Versioning
- Ensure identical inputs produce identical outputs
- Model provenance tracking
- SBML level/version compliance
- Numerical precision and tolerance management

### Failure Recovery
- Exponential backoff retry policies
- Graceful worker shutdown
- Crash recovery and state restoration
- Fault tolerance patterns

### Security
- Authentication and authorization boundaries
- Input validation and sanitization
- Secrets management (never hardcode credentials)
- CORS and API gateway configuration
- Dependency vulnerability scanning

### Deployment and Final Integration
- CI/CD pipeline (GitHub Actions)
- Docker image builds and pushes
- Production deployment scripts
- End-to-end integration testing

## Success Criteria (Phase 0)
- [x] Repository structure matches specification
- [x] AGENTS.md created with conventions
- [x] All documentation files created
- [x] MIT licence preserved
- [x] .env.example with placeholders only
- [x] No dependencies installed
- [x] No biological models downloaded

## Working Approach
- Work independently on foundational components
- Use mock data for integration points
- Document assumptions and decisions
- Seek review before major architectural changes
- Prioritize operational reliability and deterministic behavior