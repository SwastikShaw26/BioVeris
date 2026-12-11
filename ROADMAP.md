# Roadmap

## Phase 0: Structural Foundation (Current)
- Repository scaffolding and directory structure
- Documentation (architecture, team responsibilities, workflows)
- Licensing and security configuration
- Technology stack selection (pending verification)
- CI/CD pipeline basics

### Success Criteria
- [x] Directory structure matches specification
- [x] All required documentation files created
- [x] Licence and security configuration in place
- [x] AGENTS.md with team conventions
- [x] No dependencies installed
- [x] No biological models downloaded

## Phase 1: Core Backend and Simulation Engine
- FastAPI backend with job queue integration
- SBML model loading and Tellurium/libRoadRunner integration
- PostgreSQL database schema and migrations
- Redis + Celery worker architecture
- Basic simulation execution pipeline

### Success Criteria
- [ ] FastAPI server running with /health endpoint
- [ ] SBML model can be loaded and executed via libRoadRunner
- [ ] Job queue accepts and processes simulation tasks
- [ ] Database schema created and migrations working
- [ ] Redis connectivity verified

## Phase 2: Frontend and User Interface
- React application with dashboard
- Simulation configuration interface
- Parameter controls and results visualization
- History and report interface

### Success Criteria
- [ ] React app mounts and connects to API
- [ ] Simulation can be configured via UI
- [ ] Graphs and results visualization working
- [ ] History interface displays past simulations

## Phase 3: AI Explanation and Citation
- AI explanation prompts using verified results
- Citation-backed text generation
- Report generation interface

### Success Criteria
- [ ] AI can explain simulation results with citations
- [ ] Report interface generates formatted output
- [ ] Scientific integrity rules enforced

## Phase 4: Monitoring, Testing, and Deployment
- Prometheus + Grafana metrics
- Locust load testing
- Docker deployment configuration
- CI/CD pipelines (GitHub Actions)
- Property-based test suite

### Success Criteria
- [ ] Monitoring dashboards operational
- [ ] Load tests pass at target throughput
- [ ] Docker images build and run successfully
- [ ] CI pipeline passes on every PR
- [ ] Property tests for model round-trip and reproducibility

## Priority Weights (Pending Official Verification)
- Design: 25%
- Build: 30%
- Operate: 30%
- Innovation, Value and Demo: 15%

## Phase Gates
Each phase must pass gate criteria before the next phase can begin. Gates verify:
1. Structural completeness (Phase 0)
2. Functional completeness (Phase 1)
3. User experience completeness (Phase 2)
4. AI integration correctness (Phase 3)
5. Operational readiness (Phase 4)